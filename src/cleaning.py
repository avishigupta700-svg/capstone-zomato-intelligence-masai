import numpy as np
import pandas as pd

NUM = ["distance_km", "rider_load", "prep_time_min"]
MISSING = NUM + ["weather"]
CITIES = {"Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune"}


def audit(stage, df):
    return dict(
        stage=stage, rows=len(df), missing_cells=int(df[MISSING].isna().sum().sum())
    )


def clean_orders(df):
    steps = [audit("Raw", df)]
    clean = df.drop_duplicates().copy()
    steps.append(audit("Remove exact duplicates", clean))
    clean.city = clean.city.str.strip().str.title().replace("Bangalore", "Bengaluru")
    clean.weather = clean.weather.str.strip().replace("NA", np.nan)
    steps.append(audit("Standardise city and weather", clean))
    clean.order_value_inr = pd.to_numeric(
        clean.order_value_inr.astype(str).str.replace(r"INR\s*|,", "", regex=True)
    ).astype(float)
    dates = clean.order_ts
    iso = dates.str.contains("-", regex=False)
    parsed = pd.Series(pd.NaT, index=clean.index, dtype="datetime64[ns]")
    for mask, fmt in [(iso, "%Y-%m-%d %H:%M"), (~iso, "%d/%m/%Y %H:%M")]:
        parsed.loc[mask] = pd.to_datetime(dates[mask], format=fmt)
    clean.order_ts = parsed
    steps.append(audit("Parse amounts and dates", clean))
    clean = clean.loc[clean["items"].gt(0) & ~clean.distance_km.lt(0)].copy()
    steps.append(audit("Remove impossible orders", clean))
    assert clean.order_id.is_unique and not clean.duplicated().any()
    assert set(clean.city) == CITIES and clean.distance_km.dropna().gt(0).all()
    assert clean.order_ts.between("2026-01-01", "2026-04-30 23:59").all()
    assert pd.api.types.is_numeric_dtype(clean.order_value_inr)
    return clean, steps


def flag_outliers(train, test):
    low, high = train.order_value_inr.quantile([0.25, 0.75])
    span = 1.5 * (high - low)
    return tuple(
        x.assign(
            is_value_outlier=(
                ~x.order_value_inr.between(low - span, high + span)
            ).astype(int)
        )
        for x in (train, test)
    )


def impute_train_test(train, test):
    values = train[NUM].median().to_dict()
    values["weather"] = train.weather.mode().iloc[0]
    result = tuple(x.fillna(values) for x in (train, test))
    assert all(not x.isna().any().any() for x in result)
    return result
