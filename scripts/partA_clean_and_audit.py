import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import train_test_split
from src.cleaning import (
    audit,
    clean_orders,
    flag_outliers,
    impute_train_test,
    MISSING,
    CITIES,
)
from src.report import table, write_report

raw = pd.read_csv("data/orders.csv", keep_default_na=False, na_values=[""])
df, log = clean_orders(raw)
train, test = flag_outliers(
    *train_test_split(df, test_size=0.2, stratify=df.cancelled, random_state=42)
)
a, b = impute_train_test(train, test)
for name, part in [
    ("train", train),
    ("test", test),
    ("train_imputed", a),
    ("test_imputed", b),
]:
    part.to_csv(f"data/{name}.csv", index=False)
    log.append(audit(name, part))
restaurants = pd.read_csv("data/restaurants.csv")
customers = pd.read_csv("data/customers.csv").drop(columns="city")
joined = a.merge(
    restaurants,
    how="left",
    on="restaurant_id",
    validate="many_to_one",
    indicator="_merge_restaurant",
)
joined = joined.merge(
    customers,
    how="left",
    on="customer_id",
    validate="many_to_one",
    indicator="_merge_customer",
)
assert (
    joined._merge_restaurant.eq("both").all()
    and joined._merge_customer.eq("both").all()
)
groups = joined.groupby(["city", "weather"]).agg(
    mean_eta=("delivery_time_min", "mean"),
    orders=("order_id", "size"),
    cancel_rate=("cancelled", "mean"),
)
late = (
    joined.assign(late=joined.delivery_time_min.gt(60) * 100)
    .groupby("city")
    .late.mean()
)
cities = sorted(CITIES)
weather = sorted(joined.weather.unique())
y = joined.delivery_time_min.to_numpy()
cm = joined.city.to_numpy()[:, None] == np.array(cities)
wm = joined.weather.to_numpy()[:, None] == np.array(weather)
late_np = (y > 60) @ cm.astype(float) / cm.sum(0) * 100
means = (cm.T @ (y[:, None] * wm)) / (cm.astype(int).T @ wm.astype(int))
assert np.allclose(means, groups.mean_eta.unstack().values, rtol=0, atol=1e-6) and np.allclose(
    late_np, late, rtol=0, atol=1e-6
)
skew = pd.DataFrame(
    {
        k: [a[k].skew(), np.log1p(a[k]).skew()]
        for k in ["delivery_time_min", "order_value_inr"]
    },
    index=["original", "log1p"],
)
corr = (
    a[
        [
            "distance_km",
            "prep_time_min",
            "rider_load",
            "items",
            "order_value_inr",
            "promo_used",
            "delivery_time_min",
        ]
    ]
    .corr()
    .delivery_time_min.drop("delivery_time_min")
)
corr = corr.loc[corr.abs().nlargest(3).index]
raw_train = raw.loc[raw.order_id.isin(train.order_id)].drop_duplicates()
assert raw_train.order_id.is_unique and set(raw_train.order_id) == set(train.order_id)
inconsistent = (
    (~raw_train.city.isin(CITIES))
    | raw_train.order_ts.str.contains("/")
    | raw_train.order_value_inr.astype(str).str.contains("INR")
)
quality = pd.DataFrame(
    [
        [
            "Accuracy",
            int((raw_train["items"].eq(0) | raw_train.distance_km.lt(0)).sum()),
            "Remove impossible orders",
        ],
        [
            "Completeness",
            int((raw_train[MISSING].isna().any(axis=1) | raw_train.weather.eq("NA")).sum()),
            "Decode weather then impute from training",
        ],
        [
            "Consistency",
            inconsistent.sum(),
            "Standardise city and parse both timestamps and currency",
        ],
        [
            "Timeliness",
            int((~train.order_ts.between("2026-01-01", "2026-04-30 23:59")).sum()),
            "Validate the reporting window",
        ],
    ],
    columns=["Dimension", "Distinct affected rows", "Action"],
)
samples = [
    a.loc[a.weather.eq(w), "delivery_time_min"].sample(500, random_state=42)
    for w in ["clear", "rain"]
]
normal = [stats.shapiro(s) for s in samples]
parametric = all(s.pvalue >= 0.05 for s in normal)
full = [a.loc[a.weather.eq(w), "delivery_time_min"] for w in ["clear", "rain"]]
wt = (
    stats.ttest_ind(*full, equal_var=False) if parametric else stats.mannwhitneyu(*full)
)
bycity = [a.loc[a.city.eq(c), "delivery_time_min"] for c in cities]
ct = stats.f_oneway(*bycity) if parametric else stats.kruskal(*bycity)
observed = pd.crosstab(a.payment_mode, a.cancelled)
chi, p, _, expected = stats.chi2_contingency(observed)
tests = []


def record(name, h0, h1, stat, p, decision):
    tests.append(
        [
            name,
            h0,
            h1,
            stat,
            f"{p:.4g}",
            decision if p < 0.05 else "Insufficient evidence against H0",
        ]
    )


for w, s in zip(["clear", "rain"], normal):
    record(
        "Shapiro " + w,
        "Normal ETA",
        "Non-normal ETA",
        *s,
        "Distribution departs from normality",
    )
record(
    "Welch t" if parametric else "Mann–Whitney U",
    "Same mean" if parametric else "Same ETA distribution",
    "Groups differ",
    *wt,
    "Weather groups differ in delivery time",
)
record(
    "ANOVA" if parametric else "Kruskal–Wallis",
    "No city effect",
    "At least one city differs",
    *ct,
    "Delivery times vary across cities",
)
record(
    "Chi-square",
    "Payment and cancellation independent",
    "Payment and cancellation associated",
    chi,
    p,
    "Observed cancellation share varies by payment mode",
)
m = a.delivery_time_min.mean()
err = 1.96 * a.delivery_time_min.std() / np.sqrt(len(a))
sections = [
    (
        "Cleaning and split",
        table(log)
        + f"\n\nTraining flags {train.is_value_outlier.sum()}, test flags {test.is_value_outlier.sum()}. Fences, medians and weather mode are learned on training rows. Extreme baskets are preserved.",
    ),
    ("Training data quality",
     f"Counts use the original fields of the {len(raw_train):,} distinct orders assigned to training. "
     "The cleaning log above includes impossible orders removed before splitting."
     + "\n\n" + table(quality)),
    ("City and weather", table(groups.reset_index())),
    (
        "Deliveries over 60 minutes (%)",
        table(late.rename("percent").reset_index())
        + "\n\nIndependent NumPy masks reproduce both grouped tables within 1e-6.",
    ),
    ("Skewness", table(skew, True)),
    (
        "Top numeric predictor correlations",
        table(corr.rename("Pearson r").reset_index()),
    ),
    (
        "Hypothesis tests at 5%",
        table(
            pd.DataFrame(
                tests, columns=["Test", "H0", "H1", "Statistic", "p", "Decision"]
            )
        )
        + "\n\nNormality checks determine the subsequent test family. An association cannot establish causation because payment method was not randomly assigned to customers.",
    ),
    ("Observed payment counts", table(observed, True)),
    (
        "Expected under independence",
        table(
            pd.DataFrame(expected, index=observed.index, columns=observed.columns), True
        ),
    ),
    (
        "Mean delivery time",
        f"{m:.3f} min. The 95% interval is [{m - err:.3f}, {m + err:.3f}] min. Across independent repeated samples this procedure covers the population mean about 95% of the time. A Type I error would declare a weather difference where none exists. A Type II error would miss a real difference.",
    ),
]
write_report("reports/partA_data_audit.md", "Order data audit", sections)
print(f"Maximum absolute NumPy–pandas differences: late percentage {np.max(np.abs(late_np - late)):.3g}, mean ETA {np.max(np.abs(means - groups.mean_eta.unstack().values)):.3g}")
print(
    f"{len(df)} clean orders; train {len(train)}, test {len(test)}; join and NumPy assertions passed"
)
