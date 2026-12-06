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
