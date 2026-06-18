# 🛡 Safe Route — Citizen-Powered Nighttime Safety Navigation

> Chung-ang University College of Art & Technology Advanced Programming Solo Project "Safe Route"

---

## 1. Project Overview

**Safe Route** is a web service that lets citizens report dangerous areas they
encounter at night, then uses that data to recommend safer walking routes.

| Item | Description |
|------|--------------|
| Language | Python 3.11+ |
| Key Libraries | Streamlit, Pandas, Folium, NumPy |
| Data Storage | CSV files |
| Map Engine | Folium (CartoDB Dark Matter) |

---

## 2. Folder Structure

```
safe_route/
│
├── app.py                   # Main Streamlit application
├── requirements.txt         # Required libraries
├── README.md
│
├── data/
│   ├── danger_reports.csv   # Hazard report data (auto-generated/saved)
│   └── waypoints.csv        # Major reference coordinates in Jeonju City
│
└── utils/
    ├── __init__.py
    ├── danger_calc.py       # Danger score calculation algorithm
    ├── map_utils.py          # Folium map utilities
    └── data_manager.py      # CSV read/write management
```

---

## 3. Required Libraries

```bash
pip install streamlit pandas folium streamlit-folium numpy requests
```

Or simply:
```bash
pip install -r requirements.txt
```

---

## 4. Data Structure (CSV)

### danger_reports.csv

| Column | Type | Description |
|--------|------|--------------|
| id | int | Unique report ID |
| latitude | float | Latitude (e.g., 37.5563) |
| longitude | float | Longitude (e.g., 126.9723) |
| category | str | Hazard type (Crime Incident / Intoxicated Persons / Poor Lighting / Narrow Alley / No CCTV) |
| description | str | Detailed description |
| timestamp | datetime | Time the report was submitted |
| severity | int | Severity level (1-5) |
| location_name | str | Location name |

### CCTV Public Data Integration (utils/cctv_api.py)

Real CCTV location data is sourced from the **Jeonju City Public Data Portal**
(CCTV Location Search Service, REST/XML API).

| Item | Detail |
|------|--------|
| Endpoint | `http://openapi.jeonju.go.kr/rest/cctv/getCctvList` |
| Auth | `authApiKey` query parameter (apply via data.go.kr) |
| Format | XML response |
| Key fields used | `cctvPosy` (lat), `cctvPosx` (lon), `cctvAddr`, `cctvNm` (purpose), `cameraCnt`, `manOfficial` |

**Fallback behavior:** if no API key is configured, the app automatically uses
local demo data (`data/cctv_demo.csv`) with the same column structure, so the
app runs end-to-end even before API approval. To switch to live data, set the
`JEONJU_CCTV_API_KEY` environment variable (or edit `utils/cctv_api.py`
directly) once your key is issued.

---

## 5. Streamlit Screen Layout

```
┌─────────────────────────────────────────────────────────┐
│  🛡 Safe Route                                           │
│  A Citizen-Powered Safety Map for Nighttime Walking      │
├──────────────────────┬──────────────────────────────────┤
│  [Sidebar]            │  [Main Content]                  │
│                       │                                  │
│  🗺 Danger Map         │  📊 KPI Cards (Total/Danger/Caution) │
│  🔍 Route Finder       │                                  │
│  📢 Report Hazard      │  Content depends on menu choice: │
│  📊 Statistics         │  - Folium map                    │
│  📋 Report List        │  - Route finder form + result    │
│                       │  - Hazard report form             │
│  🎛 Map Layer Settings │  - Statistics charts              │
│                       │  - Report list table              │
└──────────────────────┴──────────────────────────────────┘
```

---

## 6. Danger Score Algorithm

```
raw_score = severity × category_weight × time_weight

Category Weights:
  Crime Incident: 5.0     | Intoxicated Persons: 3.0  | Poor Lighting: 2.5
  Narrow Alley: 2.0       | No CCTV: 1.5

Time-of-Day Weights:
  00:00-05:00 (Late night): 2.0   | 05:00-07:00 (Early morning): 1.5
  07:00-22:00 (Daytime):    0.8   | 22:00-24:00 (Night):          1.8

Normalization: danger_score (0-10) = raw_score / max_possible_score × 10

Zone Classification:
  Danger ≥ 7.0   |   4.0 ≤ Caution < 7.0   |   Safe < 4.0

Route Risk:
  Route = 10 linearly interpolated coordinates
  Each coordinate's danger score is computed within a 300m radius (distance-weighted average)
  Route risk = average of all coordinate scores
```

---

## 7. How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app (from the safe_route folder)
cd safe_route
streamlit run app.py
```

The app will automatically open at `http://localhost:8501` in your browser.

---

## 8. Key Differentiators (For Presentation)

### ① Multi-Factor Risk Algorithm
- Goes beyond simple incident counts by combining **category × severity × time of day**
- Late-night hours (00:00-05:00) receive double weight, reflecting real-world risk more accurately

### ② Dark-Themed Map (CartoDB Dark Matter)
- A **nighttime map theme** tailored specifically for a night-safety service
- Three-layer visualization (heatmap + marker clusters + risk radius circles) for intuitive understanding

### ③ Citizen-Powered Crowdsourcing
- Real-time hazard reporting and storage using **only CSV files**, no database required
- Anyone can report a hazard → data accumulates → route accuracy improves over time

### ④ Multi-Route Comparison & Recommendation
- Compares a direct path plus **4 detour routes (5 total)**
- Automatically selects and highlights the route with the lowest risk score

### ⑤ Extensible Architecture
- Modular design (utils) separates algorithm, map, and data logic for easy maintenance
- Future integration with public APIs (live CCTV status, street light data) is straightforward

---

## 9. 1-Minute Demo Script

```
[0:00-0:10] App Introduction
  "Safe Route lets citizens report dangerous areas
   and receive recommendations for safer nighttime routes."

[0:10-0:25] Danger Map Tab
  → View danger markers and heatmap on the dark-themed map
  → Click a marker → view detailed popup information
  → "Crime incidents during late-night hours score up to 10/10"

[0:25-0:40] Route Finder Tab
  → Select start: Jeonju Hanok Village, destination: Jeonju Station
  → Click "Find Safe Route"
  → View comparison of 5 routes with the optimal one highlighted
  → Confirm the route on the map with a blue line

[0:40-0:52] Report Hazard Tab
  → Enter location name, type, description, severity level 5
  → Click "Submit Report" → balloon animation + success message
  → Return to Danger Map tab to see the new marker

[0:52-1:00] Closing
  "Safe Route — continuously improved through
   citizen-powered data. Thank you!"
```

---

## 10. Technology Stack Summary

```
Frontend:    Streamlit (Python web framework)
Mapping:     Folium + streamlit-folium
Data:        Pandas + CSV (lightweight file-based storage)
Algorithm:   NumPy-based weighted risk calculation
Visualization: Folium HeatMap, MarkerCluster, PolyLine
```
