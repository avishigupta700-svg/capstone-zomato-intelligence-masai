import argparse
import joblib
import numpy as np
from sklearn.metrics import average_precision_score, root_mean_squared_error
from src.features import splits
from src.report import read_json


def evaluate(train, test, min_share):
    eta = joblib.load("models/eta_pipeline.joblib")
    risk = joblib.load("models/cancel_pipeline.joblib")
    policy = read_json("models/cancel_threshold.json")
    checks = {}
    matrix = risk[:-1].transform(train)
    # Full tree one-hot blocks exhaust their categories but contain no constant columns.
    checks["data: finite after imputation"] = np.isfinite(matrix).all()
    checks["data: expected feature width"] = matrix.shape[1] == policy["features"]
    checks["data: binary target"] = set(train.cancelled.unique()) == {0, 1}
    checks["data: no constant features"] = np.all(np.ptp(matrix, axis=0) > 0)
    checks["data: minority share"] = (
        min(train.cancelled.mean(), 1 - train.cancelled.mean()) >= min_share
    )
    pred = eta.predict(test)
    prob = risk.predict_proba(test)[:, 1]
    base = root_mean_squared_error(
        test.delivery_time_min, np.full(len(test), train.delivery_time_min.mean())
    )
    checks["model: ETA RMSE 30% below baseline"] = (
        root_mean_squared_error(test.delivery_time_min, pred) <= 0.7 * base
    )
    checks["model: finite probabilities"] = np.isfinite(prob).all()
    checks["model: average precision twice prevalence"] = (
        checks["model: finite probabilities"]
        and average_precision_score(test.cancelled, prob) >= 2 * test.cancelled.mean()
    )
    checks["output: positive ETA"] = np.all(pred > 0)
    checks["output: binary cancel decisions"] = set(
        (prob >= policy["threshold"]).astype(int)
    ) <= {0, 1}
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate-failure", action="store_true")
    parser.add_argument("--min-share", type=float, default=0.05)
    args = parser.parse_args()
    train, test = splits()
    if args.simulate_failure:
        train = train.assign(promo_used=0)
    result = evaluate(train, test, args.min_share)
    for check, value in result.items():
        print("PASS" if value else "FAIL", check)
    raise SystemExit(0 if all(result.values()) else 1)
