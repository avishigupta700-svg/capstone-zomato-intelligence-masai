"""Compare final answers from both serving modes on the same labelled questions."""
from app.policy_lookup import lookup
from app.support import answer
from src.report import read_json, table


def evaluate_modes(engine, config):
    groups = {
        "Course questions": read_json("data/golden_set.json"),
        "Paraphrases and ambiguity": read_json("data/support_regressions.json"),
        "Out of scope": [{"question": q, "expected_doc_id": None} for q in read_json("data/oos_questions.json")],
    }
    holdout = read_json("data/support_holdout.json")
    existing = {case["question"] for cases in groups.values() for case in cases}
    assert existing.isdisjoint(case["question"] for case in holdout)
    groups["New supported questions"] = [case for case in holdout if case["expected_doc_id"]]
    groups["New unsupported questions"] = [case for case in holdout if not case["expected_doc_id"]]
    validation = read_json("data/support_validation.json")
    existing.update(case["question"] for case in holdout)
    assert existing.isdisjoint(case["question"] for case in validation)
    groups["Independent supported"] = [case for case in validation if case["expected_doc_id"]]
    groups["Independent unsupported"] = [case for case in validation if not case["expected_doc_id"]]
    rows = []
    for mode, respond in [("Offline", lookup), ("Semantic with intent rules", lambda q: answer(q, engine, config))]:
        for group, cases in groups.items():
            correct = 0
            for case in cases:
                response = respond(case["question"])
                expected = case["expected_doc_id"]
                correct += (response["sources"] == ([expected] if expected else [])
                            and response["refused"] == (expected is None))
            rows.append(dict(mode=mode, questions=group, correct=correct, total=len(cases)))
    return table(rows)
