"""
CCTV Public Data API Integration
Source: Jeonju City Public Data Portal - CCTV Location Search Service
API Docs: http://openapi.jeonju.go.kr/rest/cctv/getCctvList

How to use:
1. Apply for an API key at https://www.data.go.kr or the Jeonju city portal
2. Put the issued key into JEONJU_API_KEY below (or set it as an environment variable)
3. If no key is set, this module automatically falls back to local demo data,
   so the rest of the app keeps working even before the key is approved.
"""

import os
import requests
import xml.etree.ElementTree as ET
import pandas as pd

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
JEONJU_API_KEY = os.environ.get("JEONJU_CCTV_API_KEY", "5c5a632aed51ac4e4bdfe4a85a502f1d833540ddd091c6ea523794f28c735252") 
BASE_URL = "http://openapi.jeonju.go.kr/rest/cctv/getCctvList"

DEMO_CSV_PATH = "data/cctv_demo.csv"  # local fallback used when no API key is set


def is_api_key_configured() -> bool:
    """Check whether a real API key has been provided."""
    return bool(JEONJU_API_KEY.strip())


def fetch_cctv_data(search_keyword: str = "", page: int = 1, page_size: int = 100) -> pd.DataFrame:
    """
    Fetch CCTV location data.

    If JEONJU_API_KEY is configured, this calls the live Jeonju public API.
    Otherwise, it loads local demo data so the rest of the app still works.

    Parameters
    ----------
    search_keyword : str
        Optional search term (e.g. an installation purpose or address fragment).
    page : int
        Page number for pagination (default 1).
    page_size : int
        Number of records per page (default 100).

    Returns
    -------
    pd.DataFrame with columns:
        latitude, longitude, address, purpose, camera_count,
        managing_office, install_date
    """
    if not is_api_key_configured():
        return _load_demo_data()

    params = {
        "authApiKey": JEONJU_API_KEY,
        "dataValue": search_keyword,
        "startPage": page,
        "pageSize": page_size,
    }

    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        return _parse_cctv_xml(response.text)
    except requests.exceptions.RequestException as e:
        print(f"[CCTV API] Request failed, falling back to demo data: {e}")
        return _load_demo_data()


def _parse_cctv_xml(xml_text: str) -> pd.DataFrame:
    """Parse the <rfcOpenApi> XML response into a DataFrame."""
    root = ET.fromstring(xml_text)

    result_code = root.findtext("./header/resultCode")
    if result_code != "00":
        result_msg = root.findtext("./header/resultMsg", default="Unknown error")
        print(f"[CCTV API] API returned an error: {result_msg}")
        return _load_demo_data()

    records = []
    for item in root.findall("./body/data/list"):
        records.append({
            "latitude": _to_float(item.findtext("cctvPosy")),
            "longitude": _to_float(item.findtext("cctvPosx")),
            "address": item.findtext("cctvAddr", default="").strip(),
            "purpose": item.findtext("cctvNm", default="").strip(),
            "camera_count": _to_int(item.findtext("cameraCnt")),
            "camera_pixel": item.findtext("cameraPixel", default=""),
            "managing_office": item.findtext("manOfficial", default="").strip(),
            "managing_tel": item.findtext("manTel", default=""),
            "install_date": item.findtext("insYM", default=""),
            "shoot_direction": item.findtext("shootDir", default=""),
        })

    return pd.DataFrame(records)


def _to_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _to_int(val):
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _load_demo_data() -> pd.DataFrame:
    """Fallback demo data, shaped exactly like the real API response."""
    if os.path.exists(DEMO_CSV_PATH):
        return pd.read_csv(DEMO_CSV_PATH)

    # Inline fallback if even the demo CSV is missing
    return pd.DataFrame([
        {
            "latitude": 35.8156, "longitude": 127.1530,
            "address": "Jeonju-si Wansan-gu Seohak 3-gil 34",
            "purpose": "Crime Prevention", "camera_count": 1, "camera_pixel": "200",
            "managing_office": "Jeonju City Hall", "managing_tel": "063-281-2072",
            "install_date": "2011-01", "shoot_direction": "Within 100m radius",
        },
    ])


def get_coverage_gaps(reports_df: pd.DataFrame, cctv_df: pd.DataFrame, radius_km: float = 0.2) -> pd.DataFrame:
    """
    Identify hazard reports that fall outside CCTV coverage radius.
    Useful for highlighting genuine blind spots on the map.
    """
    from utils.danger_calc import haversine

    if reports_df.empty or cctv_df.empty:
        return reports_df

    gap_flags = []
    for _, report in reports_df.iterrows():
        nearby_cctv = False
        for _, cam in cctv_df.iterrows():
            if cam["latitude"] is None or cam["longitude"] is None:
                continue
            dist = haversine(report["latitude"], report["longitude"], cam["latitude"], cam["longitude"])
            if dist <= radius_km:
                nearby_cctv = True
                break
        gap_flags.append(not nearby_cctv)

    result = reports_df.copy()
    result["no_cctv_nearby"] = gap_flags
    return result
