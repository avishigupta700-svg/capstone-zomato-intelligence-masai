from collections import deque
from datetime import datetime, timezone
import json
from pathlib import Path
from threading import Lock
import numpy as np


class Monitor:
    def __init__(self):
        self.lock = Lock()
        self.total = 0
        self.errors = 0
        self.flags = deque(maxlen=100)
        self.latencies = deque(maxlen=10000)
        self.path = Path("logs/predictions.jsonl")
        self.path.parent.mkdir(exist_ok=True)

    def record(
        self, endpoint, version, prediction, confidence, latency, error=False, flag=None
    ):
        row = dict(
            timestamp=datetime.now(timezone.utc).isoformat(),
            model_version=version,
            endpoint=endpoint,
            prediction=prediction,
            confidence=confidence,
            latency_ms=round(latency, 5),
            error=error,
        )
        with self.lock:
            self.total += 1
            self.errors += int(error)
            self.latencies.append(latency)
            if flag is not None:
                self.flags.append(int(flag))
            with self.path.open("a") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")

    def summary(self):
        with self.lock:
            return {
                "total_predictions": self.total,
                "errors": self.errors,
                "last_100_flag_rate": float(np.mean(self.flags))
                if self.flags
                else None,
                "latency_percentiles_ms": np.percentile(
                    self.latencies, [50, 95, 99]
                ).tolist()
                if self.latencies
                else [],
            }
