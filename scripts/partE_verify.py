"""Run the service checks, negative controls and a real loopback Uvicorn health probe."""

import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from fastapi.testclient import TestClient
import pandas as pd
from app.main import app
from src.features import INPUTS
from src.report import write_report


def execute(command, expected=0):
    command = [sys.executable, *command]
    r = subprocess.run(command, capture_output=True, text=True)
    output = (r.stdout + r.stderr).strip()
    if r.returncode != expected:
        raise RuntimeError(output)
    return (
        "```text\n$ python "
        + " ".join(command[1:])
        + "\n"
        + output
        + f"\nexit {r.returncode}\n```"
    )


if __name__ == "__main__":
    api = execute(["tests/api_checks.py"])
    good = execute(["mlops/pipeline_gates.py"])
    fail = execute(["mlops/pipeline_gates.py", "--simulate-failure"], 1)
    rows = (
        pd.read_csv("data/test.csv")[INPUTS]
        .dropna()
        .sample(200, random_state=42)
        .to_dict("records")
    )
    with TestClient(app) as client:
        for i, row in enumerate(rows):
            route = "/predict/cancel-risk" if i % 2 else "/predict/eta"
            res = client.post(route, json=row)
            res.raise_for_status()
        stats = app.state.monitor.summary()
    assert stats["total_predictions"] == 200 and stats["errors"] == 0
    lines = Path("logs/predictions.jsonl").read_text().splitlines()[-20:]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
    ]
    process = subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    try:
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                    "http://127.0.0.1:" + str(port) + "/health", timeout=2
                ) as response:
                    health = json.load(response)
                break
            except OSError:
                if process.poll() is not None:
                    raise RuntimeError("Uvicorn stopped during startup")
                time.sleep(0.2)
        else:
            raise TimeoutError("Local Uvicorn health probe timed out")
        assert health == {"status": "ok"}
    finally:
        process.terminate()
        process.wait(timeout=15)
    latency = stats["latency_percentiles_ms"]
    docker = (
        "Docker executable unavailable in this run. The permitted local Uvicorn alternative was exercised."
        if not shutil.which("docker")
        else "Uvicorn verified here. Run the documented Docker commands to verify the image separately."
    )
    sections = [
        ("API checks", api),
        ("Passing release gates", good),
        ("Deliberately failing release gate", fail),
        (
            "Service startup",
            f"{docker} Uvicorn listened on loopback port {port}. GET /health returned {json.dumps(health)}. The Dockerfile can be built with `docker build -t zomato-intelligence .` and run with `docker run --rm -p 8000:8000 zomato-intelligence`. The assessed endpoint refuses policy questions when semantic retrieval assets are unavailable. The optional keyword demo uses /support/demo.",
        ),
        (
            "Latency on 200 alternating prediction requests",
            f"| Requests | Errors | P50 ms | P95 ms | P99 ms | Last 100 risk flags |\n|---:|---:|---:|---:|---:|---:|\n| 200 | {stats['errors']} | {latency[0]:.3f} | {latency[1]:.3f} | {latency[2]:.3f} | {stats['last_100_flag_rate']:.1%} |\n\nMiddleware latency includes request validation and prediction. P99 captures slow outliers customers experience even when mean latency is low. The ETA confidence field uses the validation fraction within ten minutes. Classification confidence uses the model score assigned to the selected action and is uncalibrated.",
        ),
        ("Twenty prediction logs", "```jsonl\n" + "\n".join(lines) + "\n```"),
    ]
    write_report("docs/verification_log.md", "Executable verification log", sections)
    print(
        f"API parity and 422 passed; release gates passed and negative control exited 1; Uvicorn healthy; 200 requests, p95 {latency[1]:.3f} ms"
    )
