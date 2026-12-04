import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

NUMERIC = [
    "items",
    "order_value_inr",
    "distance_km",
    "prep_time_min",
    "rider_load",
    "promo_used",
]
WEATHER = ["clear", "rain", "heavy_rain", "missing"]


def psi(ref, current):
    a = np.asarray(ref, dtype=float) / sum(ref)
    b = np.asarray(current, dtype=float) / sum(current)
    a = np.where(a == 0, 1e-4, a)
    b = np.where(b == 0, 1e-4, b)
    return float(((b - a) * np.log(b / a)).sum())


def compare(ref, current):
    result = []

    def add(col, n, value, ks=None, p=None):
        label = (
            "significant drift"
            if value > 0.2
            else "monitor"
            if value >= 0.1
            else "no drift"
        )
        result.append(
            dict(
                feature=col,
                role="not a model feature" if col == "prep_time_min" else "model input",
                bins=n,
                KS=ks,
                p=p,
                PSI=value,
                status=label,
            )
        )

    for col in NUMERIC:
        a = ref[col].dropna()
        b = current[col].dropna()
        edges = np.unique(np.quantile(a, np.linspace(0, 1, 11)))
        if len(edges) < 2:
            edges = np.array([-np.inf, np.inf])
        else:
            edges[[0, -1]] = [-np.inf, np.inf]
        ks, p = ks_2samp(a, b)
        add(
            col,
            len(edges) - 1,
            psi(np.histogram(a, edges)[0], np.histogram(b, edges)[0]),
            ks,
            p,
        )

    def counts(df):
        return (
            df.weather.fillna("missing").value_counts().reindex(WEATHER, fill_value=0)
        )

    add("weather", 4, psi(counts(ref), counts(current)))
    return pd.DataFrame(result)


def shift(data):
    shifted = data.copy()
    shifted.distance_km += 4
    heavy = shifted.weather.eq("heavy_rain")
    needed = round(0.25 * len(data)) - heavy.sum()
    ix = np.random.default_rng(42).choice(
        shifted.index[~heavy], size=needed, replace=False
    )
    shifted.loc[ix, "weather"] = "heavy_rain"
    return shifted
