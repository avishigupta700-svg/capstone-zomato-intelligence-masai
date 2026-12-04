from collections import Counter
from functools import lru_cache
import os
from pathlib import Path
import re
import chromadb
from chromadb.config import Settings
import numpy as np
from sentence_transformers import SentenceTransformer, CrossEncoder
import torch
from src.report import read_json

ENCODER = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"
ENCODER_REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
RERANKER_REV = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
COLLECTION = "help_center_minilm_v1"


def model_path(repo):
    root = os.environ.get("ZOMATO_MODEL_DIR")
    return str(Path(root) / repo.split("/")[-1]) if root else repo


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def chunks(text, size=300):
    if len(text) <= size:
        return [text]
    cut = text.rfind(" ", 0, size)
    if cut <= 0:
        cut = size
    return [text[:cut]] + chunks(text[cut:].lstrip(), size)


@lru_cache(maxsize=1)
def encoder():
    torch.set_num_threads(1)
    return SentenceTransformer(model_path(ENCODER), device="cpu", revision=ENCODER_REV)


@lru_cache(maxsize=1)
def reranker():
    return CrossEncoder(model_path(RERANKER), device="cpu", revision=RERANKER_REV)


def store():
    return chromadb.PersistentClient(
        path="chroma_store", settings=Settings(anonymized_telemetry=False)
    )


def corpus():
    return {row["doc_id"]: row["text"] for row in read_json("data/help_center.json")}


def build_index():
    docs = corpus()
    ids = list(docs)
    texts = [f"{i}: {docs[i]}" for i in ids]
    assert all(len(chunks(t)) == 1 for t in texts + list(docs.values()))
    vectors = encoder().encode(texts, normalize_embeddings=True)
    assert vectors.shape == (len(ids), 384) and np.allclose(
        np.linalg.norm(vectors, axis=1), 1, atol=1e-6
    )
    client = store()
    collection = client.get_or_create_collection(
        COLLECTION, metadata={"hnsw:space": "cosine"}, embedding_function=None
    )
    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=vectors.tolist(),
        metadatas=[{"category": i.split("-")[1]} for i in ids],
    )
    stale = set(collection.get()["ids"]) - set(ids)
    if stale:
        collection.delete(ids=sorted(stale))
    assert collection.count() == len(ids)
    return collection.count()


class Retrieval:
    def __init__(self):
        self.docs = corpus()
        self.collection = store().get_collection(COLLECTION, embedding_function=None)
        self.texts = {k: f"{k}: {v}" for k, v in self.docs.items()}
        self.bags = {k: Counter(tokens(v)) for k, v in self.texts.items()}
        self.df = Counter(t for bag in self.bags.values() for t in bag)
        self.avg_len = np.mean([sum(b.values()) for b in self.bags.values()])

    def dense(self, question, category=None):
        vector = encoder().encode([question], normalize_embeddings=True)
        params = {"where": {"category": category}} if category else {}
        result = self.collection.query(
            query_embeddings=vector.tolist(), n_results=10, **params
        )
        return list(zip(result["ids"][0], [1 - d for d in result["distances"][0]]))

    def bm25(self, question):
        result = []
        for doc, bag in self.bags.items():
            score = 0.0
            for term in tokens(question):
                freq = bag[term]
                idf = np.log1p(
                    (len(self.docs) - self.df[term] + 0.5) / (self.df[term] + 0.5)
                )
                score += (
                    idf
                    * freq
                    * 2.5
                    / (freq + 1.5 * (0.25 + 0.75 * sum(bag.values()) / self.avg_len))
                )
            if score > 0:
                result.append((doc, score))
        return sorted(result, key=lambda p: (-p[1], p[0]))[:10]

    def rankings(self, question, method="all"):
        dense = self.dense(question)
        ranks = {"dense": [i for i, _ in dense]}
        if method == "dense":
            return ranks, dense[0][1]
        ranks["BM25"] = [i for i, _ in self.bm25(question)]
        if method == "BM25":
            return ranks, dense[0][1]
        fusion = Counter()
        for order in ranks.values():
            for k, doc in enumerate(order, 1):
                fusion[doc] += 1 / (60 + k)
        hybrid = sorted(fusion, key=lambda doc: (-fusion[doc], doc))[:10]
        ranks["hybrid"] = hybrid
        if method in ("all", "reranked"):
            scores = reranker().predict(
                [(question, self.texts[i]) for i in hybrid], show_progress_bar=False
            )
            ranks["reranked"] = [hybrid[i] for i in np.argsort(-scores, kind="stable")]
        return ranks, dense[0][1]
