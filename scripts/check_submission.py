"""Read-only submission checks for a full Git checkout."""
import hashlib
import json
import math
import subprocess
from pathlib import Path

from check_raw_data import read_csv, verify

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REQUIRED = """
README.md requirements.txt Dockerfile .dockerignore .gitignore data/generate_data.py
scripts/reproduce.py scripts/check_raw_data.py scripts/partA_clean_and_audit.py
scripts/partB_eta.py scripts/partB_cancel.py scripts/partB_neural.py
scripts/partC_customer_intelligence.py scripts/partD_build_index.py
scripts/partD_evaluate.py scripts/partE_responsible_ai.py scripts/partE_verify.py
reports/partA_data_audit.md reports/partB_eta_model.md reports/partB_cancel_risk.md
reports/partB_neural_challenger.md reports/partC_customer_intelligence.md
reports/partD_support_assistant.md reports/partE_serving_and_responsible_ai.md
docs/decisions.md docs/model_card_eta.md docs/model_card_cancel_risk.md
docs/reproduction.md docs/verification_log.md app/main.py mlops/pipeline_gates.py
models/eta_pipeline.joblib models/cancel_pipeline.joblib models/cancel_mlp.pt
models/cancel_threshold.json experiments/experiment_log.csv experiments/human_accuracy.csv
data/orders.csv data/restaurants.csv data/customers.csv data/anomaly_truth.csv
data/interactions.csv data/tickets.csv data/help_center.json data/golden_set.json
data/oos_questions.json data/train.csv data/test.csv data/train_imputed.csv data/test_imputed.csv
""".split()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def files():
    tracked = set(git("ls-files").splitlines())
    for name in REQUIRED:
        path = ROOT / name
        require(name in tracked and path.is_file() and path.stat().st_size, f"Missing or empty {name}")
    for name in tracked:
        path = ROOT / name
        require(path.suffix.lower() not in {".ipynb", ".pdf", ".png", ".jpg", ".jpeg", ".mp4", ".gif"}
                and "chroma_store" not in path.parts and name != "logs/predictions.jsonl",
                f"Review tracked artifact {name}")
        if path.suffix in {".pt", ".joblib"}:
            require(path.stat().st_size < 25_000_000, f"Oversized model {name}")


def datasets():
    verify(DATA)
    for name, count in (("customers", 1800), ("restaurants", 240), ("interactions", 19694)):
        require(len(read_csv(DATA / f"{name}.csv")) == count, f"Unexpected {name} count")
    questions = json.loads((DATA / "oos_questions.json").read_text())
    require(len(questions) == len(set(questions)) == 8, "Expected eight distinct OOS questions")
    valid = {r["order_id"] for r in read_csv(DATA / "orders.csv")
             if int(r["items"]) > 0 and float(r["distance_km"] or 0) >= 0}
    seen = set()
    for split, count in (("train", 9568), ("test", 2392)):
        rows = read_csv(DATA / f"{split}.csv")
        ids = {r["order_id"] for r in rows}
        require(len(rows) == len(ids) == count and ids.isdisjoint(seen), f"Invalid {split} IDs")
        seen.update(ids)
        filled = read_csv(DATA / f"{split}_imputed.csv")
        require(len(filled) == count and {r["order_id"] for r in filled} == ids,
                f"Imputation changed {split} membership")
        require(all(v and v.strip().lower() not in {"", "nan", "na", "null"}
                    for r in filled for v in r.values()), f"Missing imputed {split} value")
    require(seen == valid, "Split coverage differs from valid orders")


def evidence():
    runs = read_csv(ROOT / "experiments/experiment_log.csv")
    digest = hashlib.sha256((DATA / "train.csv").read_bytes()).hexdigest()
    require(len(runs) == len({r["run_id"] for r in runs}) >= 12 and runs[-1]["run_id"] == "FINAL",
            "Check run count, unique IDs and FINAL row")
    for row in runs:
        require(row["data_version"] == digest, "Training data hash mismatch")
        for key in ("test_rmse", "test_mae", "test_r2"):
            require(math.isfinite(float(row[key])) if row["run_id"] == "FINAL" else not row[key],
                    f"Check {key} in {row['run_id']}")
    scores = read_csv(ROOT / "experiments/human_accuracy.csv")
    require(sorted(int(r["id"]) for r in scores) == list(range(1, 9))
            and all(1 <= int(r["accuracy"]) <= 5 for r in scores), "Invalid human ratings")
    exits = [s for s in (ROOT / "docs/reproduction.md").read_text().splitlines() if s.startswith("exit ")]
    require(exits == ["exit 0"] * 12, "Expected twelve successful reproduction stages")
    log = (ROOT / "docs/verification_log.md").read_text()
    require("pipeline_gates.py\n" in log and "exit 0" in log and "--simulate-failure" in log
            and "FAIL data:" in log and "exit 1" in log, "Missing gate evidence")


def history():
    require(git("rev-parse", "--is-shallow-repository") == "false", "Fetch full history first")
    days = set()
    subjects = set()
    for line in git("log", "--no-merges", "--format=%as %h %s").splitlines():
        day, sha, subject = line.split(" ", 2)
        if "2026-12-01" <= day <= "2026-12-20":
            if len(subject.split()) < 5:
                print(f"WARNING short subject {sha}: {subject}")
                continue
            days.add(day)
            subjects.add(subject)
    print(f"{len(subjects)} distinct qualifying subjects across {len(days)} author dates")
    require(len(subjects) >= 12 and len(days) >= 8, "Below commit or day minimum")


if __name__ == "__main__":
    failed = False
    for check in (files, datasets, evidence, history):
        try:
            check()
            print("PASS", check.__name__)
        except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
            print("FAIL", check.__name__, error)
            failed = True
    raise SystemExit(int(failed))
