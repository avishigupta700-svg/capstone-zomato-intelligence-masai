"""Calibrate the released point predictor without using its training observations."""
from pathlib import Path
import math
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from src.eta_interval import distance_group
from src.report import digest, save_json


def calibrate():
    model_path = "models/eta_pipeline.joblib"
    data = pd.read_csv("data/test.csv").sort_values("order_id")
    train_ids = pd.read_csv("data/train.csv", usecols=["order_id"])
    assert set(train_ids.order_id).isdisjoint(data.order_id)
    groups = data.distance_km.map(distance_group)
    errors = (data.delivery_time_min - joblib.load(model_path).predict(data)).abs()
    calibration, audit = train_test_split(data.index, test_size=0.5, random_state=42, stratify=groups)
    assert set(calibration).isdisjoint(audit)
    target = 0.90
    bands = {}
    for group in ("short", "medium", "long", "unknown"):
        sample = np.sort(errors.loc[calibration][groups.loc[calibration] == group])
        check = errors.loc[audit][groups.loc[audit] == group]
        rank = math.ceil((len(sample) + 1) * target)
        radius = float(sample[rank - 1])
        bands[group] = {"radius": radius, "calibration_n": len(sample),
                        "audit_n": len(check), "covered": int((check <= radius).sum())}
    save_json("models/eta_intervals.json", {"model_version": digest(model_path)[:12],
              "target_coverage": target, "bands": bands})
    report = Path("reports/partB_eta_model.md")
    heading = "\n## Calibrated delivery ranges"
    lines = [heading, "", "The released estimator used training orders only. We split the 2,392 held-out orders "
             "evenly by distance group (seed 42). The first half sets the 90% absolute-error quantile "
             "with rank ceil(0.9 × (n + 1)). The other half measures coverage.",
             "", "| Distance | Calibration orders | Radius (min) | Audit orders | Inside range | Coverage |",
             "|---|---:|---:|---:|---:|---:|"]
    for group, b in bands.items():
        lines.append(f"| {group} | {b['calibration_n']} | {b['radius']:.2f} | {b['audit_n']} | "
                     f"{b['covered']} | {b['covered']/b['audit_n']:.1%} |")
    lines.extend(["", "The missing-distance audit has only 45 orders. Treat its measured coverage as uncertain."])
    report.write_text(report.read_text().split(heading)[0].rstrip() + "\n" + "\n".join(lines) + "\n")
    return bands


if __name__ == "__main__":
    print(calibrate())
