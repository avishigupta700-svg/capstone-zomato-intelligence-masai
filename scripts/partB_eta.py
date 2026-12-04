"""Fold-specific preprocessing, exhaustive grids and seeded random search."""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.metrics import (
    root_mean_squared_error as rmse,
    mean_absolute_error,
    r2_score,
)
from sklearn.model_selection import KFold, ParameterSampler, train_test_split
from sklearn.neighbors import KNeighborsRegressor
from xgboost import XGBRegressor
from src.features import splits, build_features, preprocessor, pipeline, REGISTER
from src.report import digest, table, write_report

train, test = splits()
counts = train.restaurant_id.value_counts().to_dict()
data = build_features(train, counts)
y = train.delivery_time_min.to_numpy()
fit, val = train_test_split(np.arange(len(train)), test_size=0.2, random_state=42)
folds = list(KFold(5, shuffle=True, random_state=42).split(train))
version = digest("data/train.csv")


def design(a, b, linear):
    processor = preprocessor(linear)
    return (
        processor.fit_transform(data.iloc[a]),
        processor.transform(data.iloc[b]),
        processor,
    )


# Fit preprocessing separately in each fold. Reuse only across candidates on that fold.
designs = {}
for linear in (False, True):
    designs[linear] = [design(a, b, linear)[:2] for a, b in folds]
hold = {linear: design(fit, val, linear) for linear in designs}
records = []
candidates = []


def evaluate(name, model, params, linear=True):
    errors = []
    for (a, b), (xa, xb) in zip(folds, designs[linear]):
        fitted = clone(model).fit(xa, y[a])
        errors.append(rmse(y[b], fitted.predict(xb)))
    xa, xb, _ = hold[linear]
    fitted = clone(model).fit(xa, y[fit])
    error = rmse(y[val], fitted.predict(xb))
    records.append(
        dict(
            run_id=f"R{len(records) + 1:03}",
            model=name,
            data_version=version,
            params_json=json.dumps(params),
            cv_rmse_mean=np.mean(errors),
            cv_rmse_std=np.std(errors),
            val_rmse=error,
            test_rmse=None,
            test_mae=None,
            test_r2=None,
            notes="Shared validation split; five shuffled folds",
        )
    )
    candidates.append((name, model, linear))
    return fitted


evaluate("Linear", LinearRegression(), {})
for k in range(3, 32, 2):
    evaluate("kNN", KNeighborsRegressor(n_neighbors=k), {"k": k})
for family, cls in [("Ridge", Ridge), ("Lasso", Lasso), ("ElasticNet", ElasticNet)]:
    for alpha in np.logspace(-4, 2, 8):
        evaluate(family, cls(alpha=alpha), {"alpha": alpha})
forest = evaluate(
    "RandomForest",
    RandomForestRegressor(
        n_estimators=65,
        max_depth=14,
        min_samples_leaf=5,
        oob_score=True,
        random_state=42,
        n_jobs=1,
    ),
    {"trees": 65, "depth": 14, "leaf": 5},
    False,
)
xf, xv, treeprep = hold[False]
rf_r2 = forest.score(xv, y[val])
perm = permutation_importance(
    forest,
    xv,
    y[val],
    n_repeats=3,
    random_state=42,
    scoring="neg_root_mean_squared_error",
)


def top(values, names):
    return (
        pd.Series(values, index=names)
        .nlargest(5)
        .rename_axis("feature")
        .reset_index(name="importance")
    )


names = treeprep.get_feature_names_out()
xgb = XGBRegressor(
    n_estimators=400,
    learning_rate=0.07,
    max_depth=3,
    n_jobs=1,
    random_state=42,
    early_stopping_rounds=15,
)
xgb.fit(xf, y[fit], eval_set=[(xv, y[val])], verbose=False)
space = {
    "max_depth": [2, 3, 4, 5],
    "learning_rate": [0.04, 0.08, 0.12],
    "subsample": [0.8, 1.0],
    "n_estimators": [60, 100, 140],
}
for params in ParameterSampler(space, n_iter=20, random_state=42):
    evaluate(
        "XGBoost", XGBRegressor(**params, n_jobs=1, random_state=42), params, False
    )
params = {"n_estimators": xgb.best_iteration + 1, "max_depth": 3, "learning_rate": 0.07}
evaluate(
    "XGBoost early-stop configuration",
    XGBRegressor(**params, n_jobs=1, random_state=42),
    params,
    False,
)
log = pd.DataFrame(records)
best = log.val_rmse.idxmin()
name, model, linear = candidates[best]
final = pipeline(clone(model), counts, linear).fit(train, y)
yp = final.predict(test)
yt = test.delivery_time_min
final_row = records[best] | dict(
    run_id="FINAL",
    test_rmse=rmse(yt, yp),
    test_mae=mean_absolute_error(yt, yp),
    test_r2=r2_score(yt, yp),
    notes="Selected by validation RMSE; refitted on full training data",
)
pd.DataFrame(records + [final_row]).to_csv(
    "experiments/experiment_log.csv", index=False
)
path = "models/eta_pipeline.joblib"
joblib.dump(final, path, compress=3)
assert Path(path).stat().st_size < 25_000_000
base = rmse(yt, np.repeat(y.mean(), len(test)))
lin = pipeline(LinearRegression(), counts).fit(train, y)
x = lin[:-1].transform(train)
rank = np.linalg.matrix_rank(np.column_stack([np.ones(len(x)), x]))
assert rank == x.shape[1] + 1
names_lin = lin["preprocess"].get_feature_names_out()
coefs = pd.Series(lin["model"].coef_, index=names_lin)
terms = coefs.loc[coefs.abs().nlargest(3).index]
lidx = log.loc[log.model.eq("Lasso"), "cv_rmse_mean"].idxmin()
lmodel = pipeline(clone(candidates[lidx][1]), counts).fit(train, y)
zeros = names_lin[lmodel["model"].coef_ == 0]
errors = test.assign(
    residual=yt - yp,
    band=pd.cut(
        test.distance_km, [-np.inf, 3, 7, np.inf], labels=["short", "medium", "long"]
    )
    .astype("string")
    .fillna("distance missing"),
)


def segment(key):
    return (
        errors.groupby(key)
        .residual.agg(
            n="size", RMSE=lambda g: np.sqrt(np.mean(g**2)), residual_SD="std"
        )
        .reset_index()
    )


bands = segment("band")
summary = log.loc[
    log.groupby("model").cv_rmse_mean.idxmin(),
    ["model", "params_json", "cv_rmse_mean", "val_rmse"],
]
cats = lin["preprocess"].named_transformers_["cat"][-1].categories_
from src.features import CATEGORICAL

baselines = dict(zip(CATEGORICAL, [str(z[0]) for z in cats]))
explanations = []
for term, v in terms.items():
    cat = next((c for c in CATEGORICAL if term.startswith(c + "_")), None)
    unit = (
        f"versus {baselines[cat]} within {cat}"
        if cat
        else "per one training standard deviation"
    )
    explanations.append(f"{term}: {v:+.2f} minutes {unit}, other inputs held fixed.")
improvement = 1 - final_row["test_rmse"] / base
sections = [
    (
        "Checkout estimate",
        f"Predict delivery_time_min with minimum RMSE in minutes. Baseline predicts the training mean. Test baseline {base:.3f}, selected {name} {final_row['test_rmse']:.3f}. Reduction {improvement:.1%} against a 30% target. A typical absolute error is {final_row['test_mae']:.2f} minutes.",
    ),
    (
        "Feature availability",
        REGISTER
        + "\n\nFrequency counts use the full training split and no target labels. The saved feature step retains those counts. Unknown restaurant IDs map to zero. Historical lookup values come from the versioned restaurant table.",
    ),
    (
        "Model selection",
        table(summary)
        + "\n\nAll runs are in experiments/experiment_log.csv. Five training folds select family hyperparameters. Final selection uses the same 20% training holdout across candidates. Only the selected pipeline receives final test metrics in the log.",
    ),
    (
        "Nearest neighbours",
        table(log[log.model.eq("kNN")][["params_json", "cv_rmse_mean"]]),
    ),
    (
        "Linear terms and identifiability",
        f"Rank including intercept {rank}/{x.shape[1] + 1}. "
        + " ".join(explanations)
        + f" Lasso zeroed {len(zeros)} coefficients: {', '.join(zeros)}. L1 shrinkage can remove a term exactly; L2 continuously shrinks its magnitude. A zero dummy has the same fitted contribution as its baseline.",
    ),
    (
        "Tree evidence",
        f"Forest OOB R² {forest.oob_score_:.4f}, validation R² {rf_r2:.4f}. XGBoost best zero-based iteration {xgb.best_iteration}. Impurity credits split reductions, while permutation measures validation loss after disrupting a feature. Correlated inputs can split the credit.\n\n"
        + table(top(forest.feature_importances_, names))
        + "\n\n"
        + table(top(perm.importances_mean, names)),
    ),
    (
        "Test residuals",
        f"Actual minus predicted mean {errors.residual.mean():.3f}, SD {errors.residual.std():.3f}. Bands are ≤3 km, (3, 7] km and >7 km.\n\n"
        + table(segment("city"))
        + "\n\n"
        + table(bands)
        + f"\n\nResidual SD changes from {bands.set_index('band').loc['short', 'residual_SD']:.2f} minutes on short trips to {bands.set_index('band').loc['long', 'residual_SD']:.2f} on long trips. Largest band RMSE occurs for {bands.loc[bands.RMSE.idxmax(), 'band']}. Show a wider ETA range there. Synthetic travel patterns limit transfer to real cities.",
    ),
    (
        "Saved pipeline",
        f"{Path(path).stat().st_size} bytes, SHA-256 {digest(path)}. Load only trusted model files.",
    ),
]
write_report("reports/partB_eta_model.md", "Delivery time at checkout", sections)
print(
    f"{len(records)} configurations; selected {name}; test RMSE {final_row['test_rmse']:.3f} vs {base:.3f}"
)

from src.report import save_json

validation_model = clone(model).fit(hold[linear][0], y[fit])
coverage = float(np.mean(abs(validation_model.predict(hold[linear][1]) - y[val]) <= 10))
save_json(
    "models/eta_meta.json",
    {
        "validation_within_10min": coverage,
        "features": len(final["preprocess"].get_feature_names_out()),
    },
)
