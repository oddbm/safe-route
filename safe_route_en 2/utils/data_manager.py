import pandas as pd
import os
from datetime import datetime

DATA_PATH = "data/danger_reports.csv"

COLUMNS = ["id", "latitude", "longitude", "category", "description", "timestamp", "severity", "location_name"]

CATEGORIES = ["Crime Incident", "Intoxicated Persons", "Poor Lighting", "Narrow Alley", "No CCTV"]


def load_reports() -> pd.DataFrame:
    """Load danger reports from the CSV file."""
    if os.path.exists(DATA_PATH):
        df = pd.read_csv(DATA_PATH)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df
    else:
        return pd.DataFrame(columns=COLUMNS)


def save_report(lat: float, lon: float, category: str, description: str,
                severity: int, location_name: str) -> bool:
    """Save a new danger report to the CSV file."""
    try:
        df = load_reports()
        new_id = int(df["id"].max()) + 1 if not df.empty else 1
        new_row = {
            "id": new_id,
            "latitude": lat,
            "longitude": lon,
            "category": category,
            "description": description,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "severity": severity,
            "location_name": location_name,
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(DATA_PATH, index=False)
        return True
    except Exception as e:
        print(f"Save error: {e}")
        return False


def delete_report(report_id: int) -> bool:
    """Delete a specific report by ID."""
    try:
        df = load_reports()
        df = df[df["id"] != report_id]
        df.to_csv(DATA_PATH, index=False)
        return True
    except Exception:
        return False


def get_stats(df: pd.DataFrame) -> dict:
    """Return a summary of report statistics."""
    if df.empty:
        return {"total": 0, "categories": {}, "avg_severity": 0}
    return {
        "total": len(df),
        "categories": df["category"].value_counts().to_dict(),
        "avg_severity": round(df["severity"].mean(), 2),
        "latest": str(df["timestamp"].max())[:16] if "timestamp" in df.columns else "-",
    }
