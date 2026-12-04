import joblib
import pandas as pd
from sklearn.metrics import (
    root_mean_squared_error,
    mean_absolute_error,
    average_precision_score,
)
from mlops.drift import compare, shift
from src.features import splits
from src.risk import operating_point
from src.report import read_json, table, write_report, digest

train, test = splits()
eta = joblib.load("models/eta_pipeline.joblib")
cancel = joblib.load("models/cancel_pipeline.joblib")
policy = read_json("models/cancel_threshold.json")
prob = cancel.predict_proba(test)[:, 1]
pred = eta.predict(test)
t = policy["threshold"]
flag = prob >= t
y = test.cancelled.to_numpy()
cities = []
eta_cities = []
for city in sorted(test.city.unique()):
    mask = test.city.eq(city).to_numpy()
    pt = operating_point(y[mask], prob[mask], t)
    cities.append(
        dict(
            city=city,
            orders=mask.sum(),
            positives=y[mask].sum(),
            selection=flag[mask].mean(),
            TPR=pt["recall"],
            FPR=pt["FP"] / (pt["FP"] + pt["TN"]),
            precision=pt["precision"],
        )
    )
    eta_cities.append(
        dict(
            city=city,
            n=mask.sum(),
            RMSE=root_mean_squared_error(test.delivery_time_min[mask], pred[mask]),
            MAE=mean_absolute_error(test.delivery_time_min[mask], pred[mask]),
        )
    )
citydf = pd.DataFrame(cities)
ratio = citydf.selection.min() / citydf.selection.max()
fair = (
    table(citydf)
    + f"\n\nDemographic parity difference {citydf.selection.max() - citydf.selection.min():.4f}, equal-opportunity difference {citydf.TPR.max() - citydf.TPR.min():.4f}, min/max selection ratio {ratio:.4f} ({'flagged below 0.80' if ratio < 0.8 else 'above 0.80'}). Per-city positive counts are small. Pool several future weeks before acting on rate gaps. Human review can catch false alarms but consumes support capacity."
)
grid = pd.read_csv("experiments/cancel_cost_sweep.csv")
# Select the higher threshold with best validation precision among operating points retaining at least one quarter of positives.
upper = grid[(grid.threshold > t) & (grid.recall >= 0.25)].sort_values(
    ["precision", "cost_per_1000"], ascending=[False, True]
)
if upper.empty:
    upper = grid[grid.threshold > t].sort_values("cost_per_1000")
high = float(upper.iloc[0].threshold)
bands = [
    (f"p < {t:.2f}", prob < t, "No action", 120, True),
    (
        f"{t:.2f} ≤ p < {high:.2f}",
        (prob >= t) & (prob < high),
        "Proactive confirmation message",
        15,
        False,
    ),
    (f"p ≥ {high:.2f}", prob >= high, "Human support call", 15, False),
]
actions = []
for band, mask, action, unit, miss in bands:
    mistakes = (y[mask] == int(miss)).sum()
    actions.append(
        dict(
            score_band=band,
            action=action,
            orders_per_1000=mask.mean() * 1000,
            modeled_cost_INR_per_1000=mistakes * unit / len(y) * 1000,
        )
    )
privacy = []
for file in [
    "orders",
    "customers",
    "restaurants",
    "anomaly_truth",
    "interactions",
    "tickets",
]:
    for field in pd.read_csv("data/" + file + ".csv", nrows=0).columns:
        if field.endswith("_id"):
            kind = "Direct identifier"
            reason = (
                "Stable key identifies a record or entity in this synthetic system."
            )
        elif field in [
            "city",
            "order_ts",
            "text",
            "monthly_orders",
            "avg_order_value_inr",
            "promo_share",
            "late_night_share",
            "distance_km",
            "order_value_inr",
            "items",
            "payment_mode",
        ]:
            kind = "Quasi-identifier"
            reason = "Location, timing, text or behaviour may enable linkage."
        else:
            kind = "Non-identifying"
            reason = "Operational feature or outcome in isolation."
        privacy.append([file + ".csv", field, kind, reason])
for name in ["help_center", "golden_set"]:
    for key in read_json("data/" + name + ".json")[0]:
        privacy.append(
            [
                name + ".json",
                key,
                "Non-identifying",
                "Public fictional policy reference or authored benchmark text.",
            ]
        )
privacy = pd.DataFrame(
    privacy, columns=["File", "Column/key", "Classification", "Reason"]
)
base = compare(train, test)
shifted = shift(test)
drift = compare(train, shifted)
assert shifted.weather.eq("heavy_rain").sum() == round(0.25 * len(test))
point = operating_point(y, prob, t)
sections = [
    (
        "Deployment contract",
        "Serve the saved ETA and cancellation pipelines from one FastAPI process. Shared feature construction includes the training restaurant frequencies. See docs/verification_log.md for API parity, negative controls and measured HTTP latency.",
    ),
    ("Unshifted input drift", table(base)),
    (
        "Stress test",
        table(drift)
        + f"\n\nDistance increased by 4 km; heavy rain rises to {shifted.weather.eq('heavy_rain').sum()} orders out of {len(shifted)}. Quantile edges use training data, duplicate edges collapse, missing weather has its own category. Investigate sustained significant PSI against business changes and logging defects. Retrain only after labelled data confirm performance deterioration and the challenger passes release gates.",
    ),
    ("City fairness", fair),
    (
        "Human oversight",
        table(actions)
        + "\n\nThe lower boundary minimises training OOF cost. The upper boundary maximises precision among higher sweep thresholds retaining ≥25% recall when available. Costs use the brief’s INR 120 missed-event and INR 15 false-contact assumptions; separate message and call labour costs are unknown. No band triggers an automatic cancellation.",
    ),
    (
        "Privacy and retention",
        table(privacy)
        + "\n\nPrediction logs omit identifiers and request bodies because operational metrics can be aggregated without customer linkage. Pseudonymisation replaces an identifier with a reversible or linkable token. Anonymisation prevents reasonable re-identification, including via combinations of indirect identifiers. Exact scores and timestamps still merit access controls and short retention.",
    ),
    (
        "Release criteria",
        "The 5% minimum minority share is configurable because genuine rare events can fall below a fixed general-purpose threshold. Monitor recall, false alarms and cost as prevalence changes.",
    ),
]
write_report(
    "reports/partE_serving_and_responsible_ai.md",
    "Serving and responsible AI",
    sections,
)
write_report(
    "docs/model_card_eta.md",
    "Delivery-time model card",
    [
        (
            "Intended use",
            "Checkout estimate in minutes for synthetic orders across five cities. Show a range where routes or conditions are uncertain.",
        ),
        (
            "Training",
            f"{len(train)} orders; split seed 42. Training SHA-256 {digest('data/train.csv')}. Fitted {type(eta['model']).__name__}.",
        ),
        (
            "Held-out evaluation",
            f"RMSE {root_mean_squared_error(test.delivery_time_min, pred):.4f}, MAE {mean_absolute_error(test.delivery_time_min, pred):.4f}.\n\n"
            + table(eta_cities),
        ),
        (
            "Limits and ethics",
            "Current rider load is assumed available. Missing distance raises uncertainty. Validate with real route and time-period data before making delivery promises or using estimates to assess workers.",
        ),
    ],
)
write_report(
    "docs/model_card_cancel_risk.md",
    "Cancellation-risk model card",
    [
        (
            "Intended use",
            "Prioritise supportive contact. A high score must never cancel an order or penalise a courier automatically.",
        ),
        (
            "Training",
            f"{policy['model']} on {len(train)} synthetic orders. SHA-256 {digest('data/train.csv')}. Threshold {t} came from out-of-fold cost.",
        ),
        (
            "Held-out results",
            f"Average precision {average_precision_score(y, prob):.5f}.\n\n"
            + table([point])
            + "\n\n"
            + fair,
        ),
        (
            "Limitations",
            "Class weighting affects calibration. Validate the score and contact cost on fresh data. Protect privacy and allow a customer or agent to correct a decision.",
        ),
    ],
)
write_report(
    "docs/decisions.md",
    "Decisions and risks",
    [
        (
            "Decision records",
            table(
                pd.DataFrame(
                    [
                        [
                            "Unobserved preparation duration",
                            "Use historical restaurant prep average",
                            "Limits leakage and increases irreducible error",
                        ],
                        [
                            "Rare costly cancellations",
                            "Use training OOF cost to set contact threshold",
                            "Saves modelled cost but depends on INR assumptions",
                        ],
                        [
                            "Private support data",
                            "Omit raw content and identifiers from prediction logs",
                            "Protects privacy but limits forensic debugging",
                        ],
                        [
                            "Small local generation model unavailable",
                            "Copy retrieved policy after a similarity guard",
                            "Stable output; a wrong source still produces a wrong answer",
                        ],
                    ],
                    columns=["Context", "Decision", "Consequence"],
                )
            ),
        ),
        (
            "Risk register",
            table(
                pd.DataFrame(
                    [
                        [
                            "Drift",
                            "Weekly PSI and labelled performance review",
                            "ML owner",
                        ],
                        [
                            "Biased interventions",
                            "Monitor city recall and review counts",
                            "Operations",
                        ],
                        [
                            "Irrelevant policy",
                            "Escalate unsupported questions and audit retrieval errors",
                            "Support lead",
                        ],
                        [
                            "Unknown production costs",
                            "Trial contact policies with human oversight",
                            "Operations",
                        ],
                    ],
                    columns=["Risk", "Control", "Owner"],
                )
            ),
        ),
    ],
)
print(
    f"5 cities; selection ratio {ratio:.3f}; shifted distance PSI {drift.loc[drift.feature.eq('distance_km'), 'PSI'].iloc[0]:.3f}"
)
