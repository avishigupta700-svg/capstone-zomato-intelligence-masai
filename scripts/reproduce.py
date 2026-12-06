"""Run all assessed stages from the repository root and record stdout."""

import os
from pathlib import Path
import subprocess
import sys

STAGES = [
    "data/generate_data.py",
    "scripts/check_raw_data.py",
    "scripts/partA_clean_and_audit.py",
    "scripts/partB_eta.py",
    "scripts/calibrate_eta.py",
    "scripts/partB_cancel.py",
    "scripts/partB_neural.py",
    "scripts/partC_customer_intelligence.py",
    "scripts/partD_build_index.py",
    "scripts/partD_evaluate.py",
    "scripts/partE_responsible_ai.py",
    "scripts/partE_verify.py",
]

if __name__ == "__main__":
    if not Path("data/generate_data.py").is_file():
        raise SystemExit("Run from the repository root.")
    evidence = [
        "# Reproduction run",
        "Commands were executed sequentially from the repository root using the same interpreter.",
    ]
    env = os.environ | {
        "PYTHONPATH": ".",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "TOKENIZERS_PARALLELISM": "false",
    }
    for script in STAGES:
        print("Running", script, flush=True)
        result = subprocess.run(
            [sys.executable, script], env=env, text=True, capture_output=True
        )
        if result.returncode:
            sys.stderr.write(result.stdout + result.stderr)
            raise SystemExit(result.returncode)
        output = result.stdout.strip()
        print(output, flush=True)
        evidence.append(
            f"## {script}\n\n```text\n$ PYTHONPATH=. python {script}\n{output}\nexit 0\n```"
        )
    Path("docs/reproduction.md").write_text("\n\n".join(evidence) + "\n")
