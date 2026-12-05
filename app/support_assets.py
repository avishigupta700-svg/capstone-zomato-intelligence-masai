"""Detect a usable local semantic index without contacting any model host."""
import os
from importlib.util import find_spec
from pathlib import Path

def semantic_available():
    if not Path("chroma_store/chroma.sqlite3").is_file():
        return False
    if any(find_spec(p) is None for p in ["chromadb","huggingface_hub","sentence_transformers"]):
        return False
    from huggingface_hub import try_to_load_from_cache
    from app.retrieval import ENCODER,ENCODER_REV,RERANKER,RERANKER_REV
    folder=os.getenv("ZOMATO_MODEL_DIR")
    for name,rev in [(ENCODER,ENCODER_REV),(RERANKER,RERANKER_REV)]:
        if folder:
            if not (Path(folder)/name.split("/")[-1]/"model.safetensors").is_file():
                return False
        elif not isinstance(try_to_load_from_cache(name,"model.safetensors",revision=rev),str):
            return False
    return True
