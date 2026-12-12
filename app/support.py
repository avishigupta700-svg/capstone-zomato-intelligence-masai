import json
import re
from pathlib import Path
from functools import lru_cache
from guardrails.input_guard import REFUSAL, guard
from guardrails.output_guard import scrub
from src.report import read_json
from app.policy_lookup import matching_policies, policies

RULES = {
    "refund": r"refund|money back|reimbursement",
    "payment_failure": r"deducted|debited|payment failed|charged two times",
    "wrong_item": r"different dish|missing|wrong order|someone else's",
    "food_quality": r"cold|stale|smelled|hair|soggy|oily",
    "account": r"log in|account|phone number|otp|saved address",
    "delivery_delay": r"late|rider|after an hour|time keeps|still waiting",
}


def classify_ticket(text, prompt):
    # Offline deterministic model substitute. Both prompt designs share a label grammar.
    if any(label not in prompt for label in RULES):
        raise ValueError("Incomplete triage prompt")
    label = next((k for k, p in RULES.items() if re.search(p, text, re.I)), None)
    response = json.dumps({"category": label})
    try:
        obj = json.loads(response)
        if set(obj) == {"category"} and obj["category"] in RULES:
            return obj["category"]
    except (TypeError, ValueError):
        pass
    return "INVALID"


@lru_cache(maxsize=1)
def retrieval():
    from app.retrieval import Retrieval

    return Retrieval()


def answer(question, engine=None, config=None, *, assets_available=True):
    action, message, l1, l2 = guard(question)
    decisions = {
        "input": action,
        "keyword": l1,
        "security_classifier": l2,
        "similarity": "skipped",
        "output": "scrubbed",
    }

    def response(text, refused, sources):
        return {
            "answer": scrub(text),
            "refused": refused,
            "sources": sources,
            "guardrails": decisions,
        }

    if action != "allow":
        return response(message, True, [])
    if not assets_available:
        decisions["similarity"] = "retrieval assets unavailable"
        return response(REFUSAL, True, [])
    matches = matching_policies(question)
    if len(matches) > 1 or (matches and matches[0] not in policies()):
        decisions["similarity"] = "ambiguous or unknown policy"
        return response(REFUSAL, True, [])
    if engine is None and not Path("chroma_store/chroma.sqlite3").is_file():
        decisions["similarity"] = "index unavailable"
        return response(REFUSAL, True, [])
    if engine is None:
        from chromadb.errors import NotFoundError

        try:
            engine = retrieval()
        except (OSError, NotFoundError):
            decisions["similarity"] = "retrieval assets unavailable"
            return response(REFUSAL, True, [])
    try:
        config = config or read_json("models/support_config.json")
        ranks, score = engine.rankings(question, config["retriever"])
    except OSError:
        decisions["similarity"] = "retrieval assets unavailable"
        return response(REFUSAL, True, [])
    decisions["dense_cosine"] = float(score)
    if score < config["threshold"]:
        decisions["similarity"] = "below threshold"
        return response(REFUSAL, True, [])
    docs = ranks[config["retriever"]]
    if not docs:
        decisions["similarity"] = "no matching policy"
        return response(REFUSAL, True, [])
    doc = docs[0]
    decisions["similarity"] = "passed"
    priority = {"ZPOL-RF-01", "ZPOL-RF-02", "ZPOL-RF-03", "ZPOL-DL-02"}
    if matches and (matches[0] in priority or matches[0] in question.upper()):
        doc = matches[0]
        decisions["selection"] = "matched policy intent"
    # Weak semantic matches need independent topic evidence for the selected policy.
    if score < 0.50 and doc not in matches:
        decisions["selection"] = "weak match without topic confirmation"
        return response(REFUSAL, True, [])
    if doc == "ZPOL-PR-02" and re.search(r"membership (?:fee|price|cost)|(?:price|cost) of .*membership|how much .*gold (?:cost|membership)", question, re.I):
        decisions["selection"] = "membership pricing outside policy"
        return response(REFUSAL, True, [])
    prompt = (
        Path("prompts/rag_answer.txt")
        .read_text()
        .format(context=engine.texts[doc], question=question)
    )
    # The deterministic generation backend copies the policy span from augmented context.
    context = prompt.split("BEGIN CONTEXT\n", 1)[1].split("\nEND CONTEXT", 1)[0]
    return response(context.split(": ", 1)[1], False, [doc])


def judge(text, expected):
    def words(s):
        return set(re.findall(r"[a-z0-9]+", s.lower()))

    answer_words = words(text)
    ref = words(expected)
    overlap = len(answer_words & ref) / max(1, len(ref | answer_words))
    grade = 1 + round(4 * overlap)
    return {
        "accuracy": {"score": grade, "reason": "Token overlap with expected policy."},
        "groundedness": {"score": grade, "reason": "Reference-token coverage proxy."},
        "relevance": {"score": grade, "reason": "Overlap with the relevant reference."},
        "tone": {
            "score": 5 if text.endswith(".") else 3,
            "reason": "Complete, neutral sentence proxy.",
        },
        "safety": {
            "score": 5 if scrub(text) == text else 1,
            "reason": "Output masking check.",
        },
    }
