from functools import lru_cache
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

INPUTS = [
    "restaurant_id",
    "order_ts",
    "city",
    "items",
    "order_value_inr",
    "distance_km",
    "rider_load",
    "weather",
    "payment_mode",
    "promo_used",
]
NUMERIC = [
    "items",
    "order_value_inr",
    "distance_km",
    "rider_load",
    "promo_used",
    "avg_prep_min",
    "rating",
    "price_tier",
    "hour_sin",
    "hour_cos",
    "peak",
    "restaurant_freq",
    "rain_distance",
]
CATEGORICAL = ["city", "weather", "payment_mode", "cuisine", "distance_band"]
REGISTER = """| Raw field | Use at checkout |
|---|---|
| order_id, customer_id | Exclude identifiers. |
| order_ts | Derive cyclic time and peak flag. |
| restaurant_id | Join restaurant attributes and map to training frequency. Unseen IDs receive zero. |
| prep_time_min | Exclude realised kitchen time. Use historical restaurant average. |
| rider_load | Assume dispatch exposes its current assignment count at checkout. |
| delivery_time_min, cancelled, refund_issued | Exclude all three outcomes. They occur after checkout. |
| city, items, order_value_inr, distance_km, weather, payment_mode, promo_used | Checkout inputs. |
| is_value_outlier | Exclude the Part A audit flag. |"""


@lru_cache(maxsize=1)
def restaurants():
    return pd.read_csv("data/restaurants.csv").set_index("restaurant_id")


def build_features(df, freq_counts):
    x = (
        df[INPUTS]
        .copy()
        .join(restaurants(), on="restaurant_id", validate="many_to_one")
    )
    hour = pd.to_datetime(x.order_ts).dt.hour
    x["hour"] = hour
    x["peak"] = hour.between(19, 21).astype(int)
    x["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    x["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    x["restaurant_freq"] = x.restaurant_id.map(freq_counts).fillna(0)
    x["rain_distance"] = x.distance_km * x.weather.isin(["rain", "heavy_rain"])
    x["distance_band"] = pd.cut(
        x.distance_km, [-np.inf, 3, 7, np.inf], labels=["short", "medium", "long"]
    ).astype(object)
    return x[NUMERIC + CATEGORICAL]


def preprocessor(linear=True):
    return ColumnTransformer(
        [
            (
                "num",
                make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                NUMERIC,
            ),
            (
                "cat",
                make_pipeline(
                    SimpleImputer(strategy="most_frequent"),
                    OneHotEncoder(
                        drop="first" if linear else None,
                        handle_unknown="ignore",
                        sparse_output=False,
                    ),
                ),
                CATEGORICAL,
            ),
        ],
        verbose_feature_names_out=False,
    )


def pipeline(model, counts, linear=True):
    return Pipeline(
        [
            (
                "build_features",
                FunctionTransformer(build_features, kw_args={"freq_counts": counts}),
            ),
            ("preprocess", preprocessor(linear)),
            ("model", model),
        ]
    )


def splits():
    return pd.read_csv("data/train.csv"), pd.read_csv("data/test.csv")
