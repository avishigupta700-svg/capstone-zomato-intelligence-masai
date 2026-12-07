"""Set ETA interval widths from out-of-fold training errors and audit them on test."""
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import KFold

from src.eta_interval import distance_group
from src.report import digest, save_json


def training_bands(model, train, target):
    errors = pd.Series(np.nan, index=train.index)
    folds = KFold(n_splits=5, shuffle=True, random_state=42)
    for fit_rows, validation_rows in folds.split(train):
        fit = train.iloc[fit_rows]
        validation = train.iloc[validation_rows]
        counts = fit.restaurant_id.value_counts().to_dict()
        estimator = clone(model).set_params(build_features__kw_args={"freq_counts": counts})
        estimator.fit(fit, fit.delivery_time_min)
        errors.loc[validation.index] = (validation.delivery_time_min - estimator.predict(validation)).abs()
    assert np.isfinite(errors).all()

    bands = {}
    for group, sample in errors.groupby(train.distance_km.map(distance_group)):
        rank = math.ceil((len(sample) + 1) * target)
        bands[group] = {"radius": float(np.sort(sample)[rank - 1]), "calibration_n": len(sample)}
    return bands


def calibrate():
    model_path = "models/eta_pipeline.joblib"
    model = joblib.load(model_path)
    train = pd.read_csv("data/train.csv")
    target = 0.90
    bands = training_bands(model, train, target)
    save_json("models/eta_intervals.json", {
        "model_version": digest(model_path)[:12], "target_coverage": target, "bands": bands,
    })

    test = pd.read_csv("data/test.csv")
    assert train.order_id.is_unique and test.order_id.is_unique
    assert set(train.order_id).isdisjoint(test.order_id)
    errors = (test.delivery_time_min - model.predict(test)).abs()
    groups = test.distance_km.map(distance_group)
    heading = "\n## Calibrated delivery ranges"
    lines = [heading, "",
             f"Five shuffled folds (seed 42) give one out-of-fold absolute error for each of the {len(train):,} training orders. "
             "Each fold fits its own restaurant counts and preprocessing. Within each distance group the radius is the error "
             "at rank ceil(0.90 × (n + 1)). The saved point model predicts the test orders for the coverage audit.", "",
             "| Distance | Calibration orders | Radius (min) | Test orders | Inside range | Coverage |",
             "|---|---:|---:|---:|---:|---:|"]
    covered_total = 0
    for group in ("short", "medium", "long", "unknown"):
        band = bands[group]
        check = errors[groups == group]
        covered = int((check <= band["radius"]).sum())
        covered_total += covered
        lines.append(f"| {group} | {band['calibration_n']} | {band['radius']:.2f} | {len(check)} | "
                     f"{covered} | {covered / len(check):.1%} |")
    summary = f"Overall coverage was {covered_total:,} of {len(test):,} test orders ({covered_total / len(test):.1%})."
    lines.extend(["", summary])
    report = Path("reports/partB_eta_model.md")
    report.write_text(report.read_text().split(heading)[0].rstrip() + "\n" + "\n".join(lines) + "\n")
    print(summary)


if __name__ == "__main__":
    calibrate()
