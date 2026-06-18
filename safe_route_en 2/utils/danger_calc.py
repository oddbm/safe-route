import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

# Base risk weight per report category
CATEGORY_WEIGHTS = {
    "Crime Incident": 5.0,
    "Intoxicated Persons": 3.0,
    "Poor Lighting": 2.5,
    "Narrow Alley": 2.0,
    "No CCTV": 1.5,
}

# Time-of-day weight (late night carries the highest risk)
def time_weight(hour: int) -> float:
    if 0 <= hour < 5:
        return 2.0   # Late night
    elif 5 <= hour < 7:
        return 1.5   # Early morning
    elif 7 <= hour < 22:
        return 0.8   # Daytime / evening
    else:
        return 1.8   # Night (22:00-24:00)

def haversine(lat1, lon1, lat2, lon2) -> float:
    """Calculate the distance between two coordinates in kilometers."""
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

def calculate_danger_score(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate a danger score for each report.
    raw_score = severity * category_weight * time_weight
    The final score is normalized to a 0-10 scale.
    """
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["hour"] = df["timestamp"].dt.hour

    df["category_weight"] = df["category"].map(CATEGORY_WEIGHTS).fillna(1.0)
    df["time_weight"] = df["hour"].apply(time_weight)
    df["raw_score"] = df["severity"] * df["category_weight"] * df["time_weight"]

    max_possible = 5 * 5.0 * 2.0  # max_severity * max_weight * max_time
    df["danger_score"] = (df["raw_score"] / max_possible * 10).clip(0, 10)

    return df

def classify_zone(score: float) -> str:
    """Classify a zone based on its danger score."""
    if score >= 7.0:
        return "Danger"
    elif score >= 4.0:
        return "Caution"
    else:
        return "Safe"

def get_zone_color(zone: str) -> str:
    colors = {"Danger": "#E53E3E", "Caution": "#ED8936", "Safe": "#38A169"}
    return colors.get(zone, "#718096")

def get_area_risk(lat: float, lon: float, df: pd.DataFrame, radius_km: float = 0.3) -> float:
    """
    Aggregate the danger score within a given radius of a coordinate.
    Weighted sum: closer reports have a larger influence.
    """
    if df.empty:
        return 0.0

    risks = []
    for _, row in df.iterrows():
        dist = haversine(lat, lon, row["latitude"], row["longitude"])
        if dist <= radius_km:
            weight = max(0.1, 1.0 - (dist / radius_km))
            risks.append(row["danger_score"] * weight)

    return min(10.0, sum(risks)) if risks else 0.0


def get_route_risk(waypoints: list, df: pd.DataFrame) -> float:
    """Calculate the total risk along a route (average of each waypoint's risk)."""
    if not waypoints or df.empty:
        return 0.0
    scores = [get_area_risk(lat, lon, df) for lat, lon in waypoints]
    return round(np.mean(scores), 2)


def apply_cctv_adjustment(lat: float, lon: float, base_score: float, cctv_df: pd.DataFrame, radius_km: float = 0.2) -> float:
    """
    Adjust a danger score based on nearby CCTV coverage.
    Each CCTV camera within radius_km reduces the score slightly,
    reflecting the real-world deterrent effect of surveillance.
    Maximum reduction is capped at 30% of the base score.
    """
    if cctv_df is None or cctv_df.empty:
        return base_score

    nearby_cameras = 0
    for _, cam in cctv_df.iterrows():
        if pd.isna(cam.get("latitude")) or pd.isna(cam.get("longitude")):
            continue
        dist = haversine(lat, lon, cam["latitude"], cam["longitude"])
        if dist <= radius_km:
            nearby_cameras += cam.get("camera_count", 1) or 1

    if nearby_cameras == 0:
        return base_score

    # Each camera reduces risk by 5%, capped at a 30% total reduction
    reduction = min(0.30, nearby_cameras * 0.05)
    return round(base_score * (1 - reduction), 2)


def calculate_danger_score_with_cctv(df: pd.DataFrame, cctv_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Same as calculate_danger_score, but additionally lowers scores
    for reports located near existing CCTV coverage.
    """
    scored = calculate_danger_score(df)

    if cctv_df is not None and not cctv_df.empty:
        scored["danger_score"] = scored.apply(
            lambda row: apply_cctv_adjustment(row["latitude"], row["longitude"], row["danger_score"], cctv_df),
            axis=1,
        )

    return scored
