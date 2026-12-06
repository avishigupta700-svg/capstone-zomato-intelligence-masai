"""Distance groups shared by calibration and serving."""
import pandas as pd


def distance_group(km):
    if pd.isna(km):
        return "unknown"
    if km <= 3:
        return "short"
    return "medium" if km <= 7 else "long"


def interval(minutes, distance, calibration):
    group = distance_group(distance)
    width = calibration["bands"][group]["radius"]
    return {"lower": max(0, minutes - width), "upper": minutes + width,
            "target_coverage": calibration["target_coverage"], "distance_group": group}
