import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_recall_fscore_support, root_mean_squared_error
from sklearn.model_selection import train_test_split
from src.features import splits
from src.recommender import ItemRecommender
from src.report import table, write_report

customers = pd.read_csv("data/customers.csv")
cols = ["monthly_orders", "avg_order_value_inr", "promo_share", "late_night_share"]
x = StandardScaler().fit_transform(customers[cols])
dist = cdist(x, x)
models = {}
fits = []
for k in range(2, 8):
    model = KMeans(n_clusters=k, n_init=10, random_state=42).fit(x)
    models[k] = model
    same = model.labels_[:, None] == model.labels_
    fits.append(
        dict(K=k, WCSS=model.inertia_, Dunn=dist[~same].min() / dist[same].max())
    )
model = models[3]
profile = customers.groupby(model.labels_)[cols].mean()
profile["customers"] = np.bincount(model.labels_)
profile["segment"] = "Occasional small baskets"
profile["action"] = "Offer low-minimum family meal bundles."
promo = profile.promo_share.idxmax()
night = profile.late_night_share.idxmax()
profile.loc[promo, ["segment", "action"]] = [
    "Frequent promo users",
    "Test a repeat-order coupon with a holdout.",
]
profile.loc[night, ["segment", "action"]] = [
    "Late-night premium baskets",
    "Schedule late-night availability reminders.",
]
pca = PCA().fit(x)
pcs = pd.DataFrame(pca.transform(model.cluster_centers_)[:, :2], columns=["PC1", "PC2"])
train, test = splits()
orders = pd.concat([train, test], ignore_index=True)
values = orders.order_value_inr
q1, q3 = values.quantile([0.25, 0.75])
iqr = q3 - q1
preds = {
    "Absolute z > 3": ((values - values.mean()) / values.std(ddof=0)).abs() > 3,
    "IQR": ~values.between(q1 - 1.5 * iqr, q3 + 1.5 * iqr),
}
features = orders[
    ["items", "order_value_inr", "distance_km", "prep_time_min", "rider_load"]
]
features = features.fillna(features.median())
for v in [0.005, 0.01, 0.02]:
    preds[f"Isolation forest {v}"] = (
        IsolationForest(contamination=v, random_state=42, n_jobs=1).fit_predict(
            features
        )
        == -1
    )
# Truth is opened only after every detector has produced flags.
truth = orders.order_id.isin(pd.read_csv("data/anomaly_truth.csv").order_id)
scores = []
for name, p in preds.items():
    pr, re, f, _ = precision_recall_fscore_support(truth, p, average="binary")
    scores.append(
        dict(
            method=name,
            flags=p.sum(),
            TP=(truth & p).sum(),
            precision=pr,
            recall=re,
            F1=f,
        )
    )
ratings = pd.read_csv("data/interactions.csv")
tr, te = train_test_split(ratings, test_size=0.2, random_state=42)
rec = ItemRecommender().fit(tr)
pred = [
    rec.predict(u, i)
    for u, i in te[["user_id", "restaurant_id"]].itertuples(index=False, name=None)
]
rmse = root_mean_squared_error(te.rating, pred)
base = root_mean_squared_error(te.rating, np.full(len(te), rec.global_mean))
rec.fit(ratings)
lists = [
    dict(user=u, rank=r, restaurant=i, prediction=value)
    for u in [1, 2, 3]
    for r, (i, value) in enumerate(rec.recommend(u), 1)
]
sparsity = 1 - len(ratings) / (3000 * 80)
sections = [
    (
        "Choosing segments",
        table(fits)
        + "\n\nChoose three clusters: the large initial drop in WCSS slows after three, and the Dunn separation is strong at this elbow. Dunn uses the minimum between-cluster point distance divided by the maximum within-cluster diameter.",
    ),
    ("Customer profiles", table(profile, True)),
    (
        "PCA",
        table(
            pd.DataFrame(
                {
                    "component": range(1, 5),
                    "variance ratio": pca.explained_variance_ratio_,
                }
            )
        )
        + f"\n\n{np.searchsorted(np.cumsum(pca.explained_variance_ratio_), 0.95) + 1} components retain 95% of variance. Projected centroids:\n\n"
        + table(pcs, True)
        + "\n\nPCA captures linear variation. The two-dimensional view loses residual differences in ordering habits.",
    ),
    (
        "Abnormal baskets",
        table(scores)
        + f"\n\nTraining value skewness is {train.order_value_inr.skew():.2f}. Choose the highest-F1 rule on this benchmark ({max(scores, key=lambda r: r['F1'])['method']}); validate it against genuinely reviewed cases before production. Many extremes can inflate the mean and SD and mask each other. Here the injections are rare and unusually far from normal orders.",
    ),
    (
        "Held-out restaurant ratings",
        f"Panel sparsity {sparsity:.4%}; global-mean RMSE {base:.5f}, item-neighbour RMSE {rmse:.5f}. For each candidate, take up to 10 restaurants the user rated in training with positive cosine similarity to the candidate, highest similarity first. Ties go to the smaller restaurant ID. Similarity is computed on user-centred ratings. Add the similarity-weighted mean of the neighbours’ centred ratings to the user’s training mean. This pools taste information across the sparse panel. A user with no useful neighbours falls back to their training mean, or the global training mean for a new user. The final lists use all ratings and exclude every observed item.\n\n"
        + table(lists),
    ),
]
write_report(
    "reports/partC_customer_intelligence.md",
    "Customers, baskets and restaurants",
    sections,
)
print(f"Three customer segments; item-based RMSE {rmse:.4f}, baseline {base:.4f}")
