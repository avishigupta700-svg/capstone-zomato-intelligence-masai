import joblib
import numpy as np
import pandas as pd
import shap
from pathlib import Path
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score as ap, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.tree import DecisionTreeClassifier, export_text
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as SamplerPipeline
from xgboost import XGBClassifier
from src.features import splits, pipeline, REGISTER
from src.report import table, write_report, save_json, digest
from src.risk import operating_point, sweep

train, test = splits()
y = train.cancelled.to_numpy()
yt = test.cancelled.to_numpy()
counts = train.restaurant_id.value_counts().to_dict()
folds = list(StratifiedKFold(5, shuffle=True, random_state=42).split(train, y))
lr = pipeline(LogisticRegression(max_iter=500), counts)
weighted = pipeline(LogisticRegression(max_iter=500, class_weight="balanced"), counts)
smote = SamplerPipeline(
    lr.steps[:-1] + [("oversample", SMOTE(random_state=42)), lr.steps[-1]]
)
forest = pipeline(
    RandomForestClassifier(
        n_estimators=90,
        max_depth=10,
        min_samples_leaf=8,
        class_weight="balanced",
        n_jobs=1,
        random_state=42,
    ),
    counts,
    False,
)
boost = pipeline(
    XGBClassifier(
        n_estimators=90,
        max_depth=3,
        learning_rate=0.055,
        scale_pos_weight=(y == 0).sum() / y.sum(),
        n_jobs=1,
        random_state=42,
    ),
    counts,
    False,
)
choices = {
    "Logistic": lr,
    "Weighted logistic": weighted,
    "SMOTE logistic": smote,
    "Weighted forest": forest,
    "XGBoost": boost,
}
oof = {}
rows = []
for name, model in choices.items():
    probs = np.zeros(len(train))
    scores = []
    for a, b in folds:
        fit = clone(model).fit(train.iloc[a], y[a])
        prob = fit.predict_proba(train.iloc[b])[:, 1]
        probs[b] = prob
        point = operating_point(y[b], prob, 0.5)
        scores.append(
            {k: point[k] for k in ["precision", "recall", "F1"]}
            | {"PR_AUC": ap(y[b], prob), "ROC_AUC": roc_auc_score(y[b], prob)}
        )
    scores = pd.DataFrame(scores)
    rows.append(
        {
            "approach": name,
            **scores.mean().to_dict(),
            "PR_SD": scores.PR_AUC.std(ddof=0),
        }
    )
    oof[name] = probs
results = pd.DataFrame(rows).sort_values("PR_AUC", ascending=False)
name = results.iloc[0].approach
chosen = clone(choices[name]).fit(train, y)
grid = sweep(y, oof[name])
threshold = float(grid.loc[grid.cost_per_1000.idxmin(), "threshold"])
grid.to_csv("experiments/cancel_cost_sweep.csv", index=False)
save_json(
    "models/cancel_threshold.json",
    dict(
        threshold=threshold,
        model=name,
        features=len(chosen["preprocess"].get_feature_names_out()),
    ),
)
path = "models/cancel_pipeline.joblib"
joblib.dump(chosen, path, compress=3)
assert Path(path).stat().st_size < 25_000_000
prob = chosen.predict_proba(test)[:, 1]
leak = LogisticRegression(max_iter=1000).fit(
    train[["refund_issued", "delivery_time_min"]], y
)
leak_auc = roc_auc_score(
    yt, leak.predict_proba(test[["refund_issued", "delivery_time_min"]])[:, 1]
)
logmetrics = []
for n, m in [("default", lr), ("weighted", weighted)]:
    m.fit(train, y)
    logmetrics.append(
        {"model": n, **operating_point(yt, m.predict_proba(test)[:, 1], 0.5)}
    )
trees = []
for depth, leaf in [(None, 1), (4, 25)]:
    tree = pipeline(
        DecisionTreeClassifier(max_depth=depth, min_samples_leaf=leaf, random_state=42),
        counts,
        False,
    ).fit(train, y)
    tr = ap(y, tree.predict_proba(train)[:, 1])
    te = ap(yt, tree.predict_proba(test)[:, 1])
    trees.append(
        dict(max_depth=str(depth), leaf=leaf, train_AP=tr, test_AP=te, gap=tr - te)
    )
root = 1 - y.mean() ** 2 - (1 - y.mean()) ** 2
assert abs(root - tree["model"].tree_.impurity[0]) < 1e-9
rules = export_text(
    tree["model"],
    feature_names=list(tree["preprocess"].get_feature_names_out()),
    max_depth=4,
)
boost.fit(train, y)
x = boost[:-1].transform(test)
explainer = shap.TreeExplainer(boost["model"])
sv = explainer.shap_values(x)
base = float(np.asarray(explainer.expected_value).item())
margin = boost["model"].predict(x, output_margin=True)
assert np.allclose(base + sv.sum(1), margin, atol=1e-4, rtol=0)
names = boost["preprocess"].get_feature_names_out()
global_imp = pd.Series(np.abs(sv).mean(0), index=names).nlargest(5)
local = []
for label, i in [
    ("highest", margin.argmax()),
    ("middle", np.argsort(margin)[len(yt) // 2]),
    ("lowest", margin.argmin()),
]:
    top = np.argsort(-abs(sv[i]))[:3]
    local.append(
        {
            "risk": label,
            "order": test.iloc[i].order_id,
            "base": base,
            "margin": margin[i],
            "three signed contributions": ", ".join(
                f"{names[j]} {sv[i, j]:+.3f}" for j in top
            ),
            "interpretation": f"{names[top[0]]} {'raises' if sv[i, top[0]] > 0 else 'lowers'} this order's model score most.",
        }
    )
policy = pd.DataFrame([operating_point(yt, prob, t) for t in [threshold, 0.5]])
example = (
    test[["order_id"]]
    .head()
    .assign(
        probability=lr.predict_proba(test.head())[:, 1], label=lr.predict(test.head())
    )
)
gap = results.iloc[0].PR_AUC - results.iloc[1].PR_AUC
sections = [
    (
        "Rare positive class",
        f"Cancelled = 1. Train {sum(y)} positives / {len(y) - sum(y)} negatives. Test {sum(yt)} positives / {len(yt) - sum(yt)} negatives. Never-cancel accuracy {1 - yt.mean():.4f}, no-skill average precision {yt.mean():.4f}. Accuracy rewards predicting the majority. ROC-AUC gives many negatives equal influence, while average precision summarises precision across positive-class recall.",
    ),
    (
        "Leakage audit",
        REGISTER
        + f"\n\nUsing only refund and actual delivery time produces test ROC-AUC {leak_auc:.5f}. Neither outcome exists at checkout.",
    ),
    (
        "Logistic operating points",
        table(logmetrics)
        + "\n\n"
        + table(example)
        + "\n\nConfusion-derived precision, recall and F1 agree with library values.",
    ),
    (
        "Five-fold training comparison",
        table(results)
        + f"\n\n{name} wins by mean average precision. Margin over runner-up {gap:.5f}, compared with winning fold SD {results.iloc[0].PR_SD:.5f}. "
        + (
            "The difference is smaller than fold variation."
            if gap < results.iloc[0].PR_SD
            else "The difference exceeds one winning fold SD."
        )
        + " SMOTE only sees the training rows of each fold.",
    ),
    (
        "Pruning",
        table(trees)
        + f"\n\nRoot Gini {root:.6f} equals the fitted impurity. Pruning changes the train–test gap from {trees[0]['gap']:.3f} to {trees[1]['gap']:.3f}.\n\n```text\n{rules}\n```",
    ),
    (
        "Cost at deployment threshold",
        f"OOF cost is 120 INR per missed cancellation and 15 INR per false alarm. The minimum across 91 thresholds was at {threshold:.2f}. The full sweep is in experiments/cancel_cost_sweep.csv. Test average precision {ap(yt, prob):.5f}.\n\n"
        + table(policy),
    ),
    (
        "XGBoost explanations",
        table(
            global_imp.rename("mean absolute SHAP").rename_axis("feature").reset_index()
        )
        + "\n\n"
        + table(local)
        + "\n\nExplanations describe the XGBoost candidate. Contributions sum with the base value to the log-odds margin within 1e-4.",
    ),
    (
        "Saved classifier",
        f"{name}, {Path(path).stat().st_size} bytes, SHA-256 {digest(path)}.",
    ),
]
write_report(
    "reports/partB_cancel_risk.md", "Cancellation decisions at checkout", sections
)
print(
    f"{name}; threshold {threshold:.2f}; test AP {ap(yt, prob):.4f}; INR {policy.iloc[0].cost_per_1000:.1f}/1000"
)
