"""
Safe Route - Nighttime Safe Route Recommendation Service
A Streamlit web application for Chung-ang University College of Art & Technology Advanced Programming Solo Project "Safe Route"
"""

import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import sys, os

# Path setup
sys.path.insert(0, os.path.dirname(__file__))

from utils.data_manager import load_reports, save_report, delete_report, get_stats, CATEGORIES
from utils.danger_calc import calculate_danger_score, calculate_danger_score_with_cctv, classify_zone, get_zone_color, get_area_risk
from utils.map_utils import generate_full_map, find_safe_route, DEFAULT_CENTER
from utils.cctv_api import fetch_cctv_data, is_api_key_configured

# ─────────────────────────────────────────────
# Page configuration
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Safe Route | Night Safety Navigation",
    page_icon="🛡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CSS styling
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Main background */
.stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #0d1117 50%, #0a1628 100%);
}

/* Top header */
.hero-header {
    background: linear-gradient(135deg, #0d1b3e, #1a3a6b);
    border: 1px solid rgba(79, 195, 247, 0.3);
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 28px;
    text-align: center;
    box-shadow: 0 0 40px rgba(79, 195, 247, 0.12);
}
.hero-header h1 {
    color: #4FC3F7;
    font-size: 2.4rem;
    font-weight: 700;
    margin: 0;
    letter-spacing: -0.5px;
}
.hero-header p {
    color: #90CAF9;
    font-size: 1rem;
    margin: 8px 0 0 0;
}

/* Cards */
.metric-card {
    background: rgba(13, 27, 62, 0.8);
    border: 1px solid rgba(79, 195, 247, 0.2);
    border-radius: 12px;
    padding: 18px 22px;
    text-align: center;
    box-shadow: 0 4px 16px rgba(0,0,0,0.3);
}
.metric-card .label {
    color: #90CAF9;
    font-size: 0.82rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 6px;
}
.metric-card .value {
    color: #4FC3F7;
    font-size: 2rem;
    font-weight: 700;
}

/* Risk badges */
.badge-danger  { background:#E53E3E22; color:#FC8181; border:1px solid #E53E3E55; border-radius:6px; padding:3px 10px; font-size:0.85rem; font-weight:600; }
.badge-caution { background:#ED893622; color:#F6AD55; border:1px solid #ED893655; border-radius:6px; padding:3px 10px; font-size:0.85rem; font-weight:600; }
.badge-safe    { background:#38A16922; color:#68D391; border:1px solid #38A16955; border-radius:6px; padding:3px 10px; font-size:0.85rem; font-weight:600; }

/* Route result card */
.route-card {
    background: linear-gradient(135deg, #0d1b3e, #112244);
    border: 1px solid rgba(79, 195, 247, 0.3);
    border-radius: 12px;
    padding: 20px 24px;
    margin-top: 12px;
}
.route-card .route-title {
    color: #4FC3F7;
    font-size: 1.1rem;
    font-weight: 700;
    margin-bottom: 8px;
}
.route-card .route-risk {
    font-size: 2rem;
    font-weight: 700;
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #080d1c 0%, #0a1225 100%);
    border-right: 1px solid rgba(79, 195, 247, 0.15);
}
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stTextInput label,
section[data-testid="stSidebar"] .stSlider label,
section[data-testid="stSidebar"] .stTextArea label {
    color: #90CAF9 !important;
    font-weight: 600;
}

/* Section divider */
.section-title {
    color: #4FC3F7;
    font-size: 1.2rem;
    font-weight: 700;
    border-left: 4px solid #4FC3F7;
    padding-left: 12px;
    margin: 20px 0 14px 0;
}

/* Alert boxes */
.alert-box {
    border-radius: 10px;
    padding: 14px 18px;
    margin: 10px 0;
    font-size: 0.9rem;
}
.alert-success { background: #1a3a2a; border: 1px solid #38A169; color: #68D391; }
.alert-warning { background: #3a2a1a; border: 1px solid #ED8936; color: #F6AD55; }
.alert-danger  { background: #3a1a1a; border: 1px solid #E53E3E; color: #FC8181; }
.alert-info    { background: #1a2a3a; border: 1px solid #4FC3F7; color: #90CAF9; }

/* Dataframe styling */
.stDataFrame { border-radius: 10px; overflow: hidden; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #1565C0, #1976D2);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    font-family: 'Inter', sans-serif;
    transition: all 0.2s;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #1976D2, #1E88E5);
    box-shadow: 0 4px 12px rgba(79, 195, 247, 0.3);
    transform: translateY(-1px);
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Session state initialization
# ─────────────────────────────────────────────
if "route_result" not in st.session_state:
    st.session_state.route_result = None
if "route_coords" not in st.session_state:
    st.session_state.route_coords = None
if "show_heatmap" not in st.session_state:
    st.session_state.show_heatmap = True

# ─────────────────────────────────────────────
# Load data
# ─────────────────────────────────────────────
df_raw = load_reports()
cctv_df = fetch_cctv_data()
df = calculate_danger_score_with_cctv(df_raw, cctv_df) if not df_raw.empty else pd.DataFrame()

# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 16px 0 8px 0;">
        <span style="font-size:2.5rem;">🛡</span>
        <div style="color:#4FC3F7; font-size:1.3rem; font-weight:700; margin-top:4px;">Safe Route</div>
        <div style="color:#607D8B; font-size:0.8rem;">Night Safety Navigation</div>
    </div>
    <hr style="border-color:rgba(79,195,247,0.2); margin: 12px 0 20px 0;">
    """, unsafe_allow_html=True)

    menu = st.radio(
        "Menu",
        ["🗺 Danger Map", "🔍 Route Finder", "📢 Report Hazard", "📊 Statistics", "📋 Report List"],
        label_visibility="collapsed",
    )

    st.markdown("<hr style='border-color:rgba(79,195,247,0.15); margin:20px 0;'>", unsafe_allow_html=True)

    # Map display options
    st.markdown("<div style='color:#90CAF9; font-size:0.85rem; font-weight:600; margin-bottom:8px;'>🎛 Map Layer Settings</div>", unsafe_allow_html=True)
    show_markers = st.checkbox("Show Danger Markers", value=True)
    show_heatmap = st.checkbox("Show Heatmap", value=True)
    show_circles = st.checkbox("Show Risk Radius", value=True)
    show_cctv = st.checkbox("Show CCTV Locations", value=True)

    st.markdown("<hr style='border-color:rgba(79,195,247,0.15); margin:20px 0;'>", unsafe_allow_html=True)

    # Data source status
    cctv_status = "🟢 Live API" if is_api_key_configured() else "🟡 Demo Data"
    st.markdown(f"""
    <div style='background:rgba(13,27,62,0.6); border-radius:8px; padding:10px 12px; font-size:0.78rem;'>
        <div style='color:#607D8B; margin-bottom:4px;'>📡 CCTV Data Source</div>
        <div style='color:#90CAF9; font-weight:600;'>{cctv_status} ({len(cctv_df)} cameras)</div>
        <div style='color:#546478; margin-top:2px;'>Source: Jeonju City Public Data Portal</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<hr style='border-color:rgba(79,195,247,0.15); margin:20px 0;'>", unsafe_allow_html=True)
    st.markdown("<div style='color:#607D8B; font-size:0.75rem; text-align:center;'>Made with ❤ as a Python course project<br>2024 Academic Year</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────
st.markdown("""
<div class="hero-header">
    <h1>🛡 Safe Route</h1>
    <p>A Citizen-Powered Safety Map for Nighttime Walking</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# KPI cards (top-level statistics)
# ─────────────────────────────────────────────
stats = get_stats(df_raw)
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""<div class="metric-card">
        <div class="label">📢 Total Reports</div>
        <div class="value">{stats['total']}</div>
    </div>""", unsafe_allow_html=True)

danger_count = len(df[df["danger_score"] >= 7.0]) if not df.empty else 0
caution_count = len(df[(df["danger_score"] >= 4.0) & (df["danger_score"] < 7.0)]) if not df.empty else 0
safe_count = len(df[df["danger_score"] < 4.0]) if not df.empty else 0

with col2:
    st.markdown(f"""<div class="metric-card">
        <div class="label">🔴 Danger Zones</div>
        <div class="value" style="color:#FC8181;">{danger_count}</div>
    </div>""", unsafe_allow_html=True)

with col3:
    st.markdown(f"""<div class="metric-card">
        <div class="label">🟡 Caution Zones</div>
        <div class="value" style="color:#F6AD55;">{caution_count}</div>
    </div>""", unsafe_allow_html=True)

with col4:
    avg_sev = stats.get("avg_severity", 0)
    st.markdown(f"""<div class="metric-card">
        <div class="label">⚡ Avg. Severity</div>
        <div class="value">{avg_sev}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════
# Menu: Danger Map
# ═══════════════════════════════════════════════
if "Danger Map" in menu:
    st.markdown('<div class="section-title">🗺 Danger Zone Map</div>', unsafe_allow_html=True)

    col_map, col_info = st.columns([2, 1])

    with col_map:
        import folium
        from folium.plugins import HeatMap, MarkerCluster
        from utils.danger_calc import calculate_danger_score, classify_zone, get_zone_color

        # Build map
        m = folium.Map(location=DEFAULT_CENTER, zoom_start=14, tiles="CartoDB dark_matter")

        if not df.empty:
            # Heatmap
            if show_heatmap:
                heat_data = [[r["latitude"], r["longitude"], r["danger_score"]] for _, r in df.iterrows()]
                HeatMap(heat_data, min_opacity=0.4, radius=40, blur=25,
                        gradient={0.2:"blue", 0.45:"lime", 0.7:"orange", 1.0:"red"}).add_to(m)

            # Markers
            if show_markers:
                cluster = MarkerCluster(name="Report List").add_to(m)
                for _, row in df.iterrows():
                    zone = classify_zone(row["danger_score"])
                    color = {"Danger":"red","Caution":"orange","Safe":"green"}[zone]
                    icon  = {"Danger":"exclamation-sign","Caution":"warning-sign","Safe":"info-sign"}[zone]
                    popup_html = f"""
                    <div style='font-family:sans-serif;min-width:180px;'>
                        <b style='color:{get_zone_color(zone)};'>{zone} Zone</b><br>
                        <b>Type:</b> {row['category']}<br>
                        <b>Description:</b> {row['description']}<br>
                        <b>Danger Score:</b> {row['danger_score']:.1f}/10<br>
                        <b>Location:</b> {row.get('location_name','Unknown')}<br>
                        <b>Time:</b> {str(row['timestamp'])[:16]}
                    </div>"""
                    folium.Marker(
                        [row["latitude"], row["longitude"]],
                        popup=folium.Popup(popup_html, max_width=260),
                        tooltip=f"{zone}: {row['category']} ({row['danger_score']:.1f} pts)",
                        icon=folium.Icon(color=color, icon=icon, prefix="glyphicon"),
                    ).add_to(cluster)

            # Risk radius circles
            if show_circles:
                for _, row in df.iterrows():
                    zone = classify_zone(row["danger_score"])
                    c = get_zone_color(zone)
                    folium.Circle([row["latitude"], row["longitude"]],
                                  radius=60 + int(row["danger_score"] * 12),
                                  color=c, fill=True, fill_color=c, fill_opacity=0.2, weight=1).add_to(m)

        # CCTV camera markers (from public data)
        if show_cctv and not cctv_df.empty:
            cctv_layer = folium.FeatureGroup(name="CCTV Cameras")
            for _, cam in cctv_df.iterrows():
                if pd.isna(cam.get("latitude")) or pd.isna(cam.get("longitude")):
                    continue
                popup_html = f"""
                <div style='font-family:sans-serif;min-width:160px;'>
                    <b style='color:#4FC3F7;'>📷 CCTV</b><br>
                    <b>Address:</b> {cam.get('address','-')}<br>
                    <b>Purpose:</b> {cam.get('purpose','-')}<br>
                    <b>Cameras:</b> {cam.get('camera_count','-')}<br>
                    <b>Managed by:</b> {cam.get('managing_office','-')}
                </div>"""
                folium.CircleMarker(
                    location=[cam["latitude"], cam["longitude"]],
                    radius=6,
                    color="#4FC3F7",
                    fill=True,
                    fill_color="#4FC3F7",
                    fill_opacity=0.9,
                    popup=folium.Popup(popup_html, max_width=240),
                    tooltip="📷 CCTV",
                ).add_to(cctv_layer)
            cctv_layer.add_to(m)

        # Route display (after route search)
        if st.session_state.route_coords:
            folium.PolyLine(st.session_state.route_coords, color="#4FC3F7", weight=5, opacity=0.9,
                            tooltip="Recommended Safe Route").add_to(m)

        # Legend
        legend_html = """<div style="position:fixed;bottom:20px;left:20px;z-index:1000;
            background:rgba(10,14,26,0.92);border-radius:10px;padding:12px 16px;color:white;
            font-family:sans-serif;font-size:12px;border:1px solid rgba(79,195,247,0.3);">
            <b>Danger Level Legend</b><br>
            <span style="color:#E53E3E;">●</span> Danger (7+ pts)<br>
            <span style="color:#ED8936;">●</span> Caution (4-7 pts)<br>
            <span style="color:#38A169;">●</span> Safe (under 4 pts)<br>
            <span style="color:#4FC3F7;">●</span> CCTV Camera
        </div>"""
        m.get_root().html.add_child(folium.Element(legend_html))
        folium.LayerControl(collapsed=False).add_to(m)

        st_folium(m, width=None, height=520)

    with col_info:
        st.markdown('<div class="section-title" style="font-size:1rem;">📊 Zone Summary</div>', unsafe_allow_html=True)

        if not df.empty:
            # Zone counts
            df["zone"] = df["danger_score"].apply(classify_zone)
            zone_counts = df["zone"].value_counts()

            for zone, badge in [("Danger","badge-danger"),("Caution","badge-caution"),("Safe","badge-safe")]:
                cnt = zone_counts.get(zone, 0)
                icon = {"Danger":"🔴","Caution":"🟡","Safe":"🟢"}[zone]
                st.markdown(f"""
                <div style="background:rgba(13,27,62,0.6);border-radius:10px;padding:12px 16px;margin-bottom:8px;border:1px solid rgba(79,195,247,0.15);">
                    <span class="{badge}">{icon} {zone}</span>
                    <span style="color:#E2E8F0;float:right;font-size:1.4rem;font-weight:700;">{cnt}</span>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="section-title" style="font-size:1rem;">🏷 Reports by Category</div>', unsafe_allow_html=True)

            cat_counts = df["category"].value_counts()
            for cat, cnt in cat_counts.items():
                pct = int(cnt / len(df) * 100)
                st.markdown(f"""
                <div style="margin-bottom:10px;">
                    <div style="display:flex;justify-content:space-between;color:#90CAF9;font-size:0.85rem;margin-bottom:3px;">
                        <span>{cat}</span><span>{cnt} ({pct}%)</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.1);border-radius:4px;height:6px;">
                        <div style="background:#4FC3F7;width:{pct}%;height:100%;border-radius:4px;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="alert-box alert-info">No report data available yet.</div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════
# Menu: Route Finder
# ═══════════════════════════════════════════════
elif "Route Finder" in menu:
    st.markdown('<div class="section-title">🔍 Safe Route Recommendation</div>', unsafe_allow_html=True)

    # Major Jeonju locations (for demo purposes)
    LOCATIONS = {
        "Jeonju Hanok Village":       [35.8157, 127.1530],
        "Jeonju Station":            [35.8447, 127.1148],
        "Jeonju City Hall":          [35.8245, 127.1490],
        "Nambu Market":              [35.8123, 127.1457],
        "Jeonju Bus Terminal":       [35.8512, 127.1278],
        "Jeonju World Cup Stadium":  [35.8400, 127.1480],
        "Deokjin Park":              [35.8458, 127.1502],
        "Gyeonggijeon Shrine":       [35.8146, 127.1505],
        "Jeonju University Area":   [35.7958, 127.1490],
        "Hyoja-dong Residential Area": [35.8312, 127.1095],
    }

    col_form, col_result = st.columns([1, 1])

    with col_form:
        st.markdown("""
        <div style="background:rgba(13,27,62,0.7);border:1px solid rgba(79,195,247,0.2);
                    border-radius:12px;padding:20px 24px;margin-bottom:16px;">
            <div style="color:#4FC3F7;font-weight:700;margin-bottom:16px;font-size:1.05rem;">📍 Enter Route</div>
        """, unsafe_allow_html=True)

        start_name = st.selectbox("🚶 Start", list(LOCATIONS.keys()), index=0)
        end_name   = st.selectbox("🏁 Destination", list(LOCATIONS.keys()), index=4)

        st.markdown("</div>", unsafe_allow_html=True)

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            find_btn = st.button("🔍 Find Safe Route", use_container_width=True, type="primary")
        with col_btn2:
            if st.button("🔄 Reset", use_container_width=True):
                st.session_state.route_result = None
                st.session_state.route_coords = None
                st.rerun()

        if find_btn:
            if start_name == end_name:
                st.markdown('<div class="alert-box alert-warning">⚠ Start and destination are the same.</div>', unsafe_allow_html=True)
            else:
                with st.spinner("🔍 Searching for the safest route..."):
                    start_coord = LOCATIONS[start_name]
                    end_coord   = LOCATIONS[end_name]
                    best_route, best_risk, all_routes = find_safe_route(start_coord, end_coord, df)

                    st.session_state.route_result = {
                        "start": start_name,
                        "end": end_name,
                        "best_risk": best_risk,
                        "all_routes": all_routes,
                    }
                    st.session_state.route_coords = best_route
                    st.rerun()

    with col_result:
        if st.session_state.route_result:
            res = st.session_state.route_result
            best_risk = res["best_risk"]
            zone = classify_zone(best_risk)
            color = get_zone_color(zone)
            badge_cls = {"Danger":"badge-danger","Caution":"badge-caution","Safe":"badge-safe"}[zone]

            st.markdown(f"""
            <div class="route-card">
                <div class="route-title">✅ Recommended Route Result</div>
                <div style="color:#90CAF9;font-size:0.9rem;margin-bottom:12px;">
                    {res['start']} → {res['end']}
                </div>
                <div style="display:flex;align-items:center;gap:16px;margin-bottom:12px;">
                    <div>
                        <div style="color:#607D8B;font-size:0.8rem;">Route Risk Score</div>
                        <div class="route-risk" style="color:{color};">{best_risk:.1f}<span style="font-size:1rem;color:#607D8B;">/10</span></div>
                    </div>
                    <div>
                        <span class="{badge_cls}">{zone} Route</span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div style="color:#90CAF9;font-size:0.9rem;font-weight:600;margin-bottom:8px;">📊 Route Comparison</div>', unsafe_allow_html=True)

            for route_info in res["all_routes"]:
                r_zone = classify_zone(route_info["risk"])
                r_color = get_zone_color(r_zone)
                is_best = route_info["risk"] == best_risk
                border = "2px solid #4FC3F7" if is_best else "1px solid rgba(79,195,247,0.15)"

                st.markdown(f"""
                <div style="background:rgba(13,27,62,0.5);border:{border};border-radius:8px;
                            padding:10px 14px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;">
                    <span style="color:#E2E8F0;font-size:0.9rem;">
                        {'⭐ ' if is_best else ''}{route_info['label']}
                    </span>
                    <span style="color:{r_color};font-weight:700;">{route_info['risk']:.1f} pts · {r_zone}</span>
                </div>
                """, unsafe_allow_html=True)

        else:
            st.markdown("""
            <div style="background:rgba(13,27,62,0.5);border:1px dashed rgba(79,195,247,0.3);
                        border-radius:12px;padding:40px;text-align:center;">
                <div style="font-size:3rem;margin-bottom:12px;">🔍</div>
                <div style="color:#607D8B;">Select a start and destination,<br>then click Find Safe Route</div>
            </div>
            """, unsafe_allow_html=True)

    # Route map
    if st.session_state.route_coords:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="section-title">🗺 Route Map</div>', unsafe_allow_html=True)

        import folium
        from folium.plugins import HeatMap, MarkerCluster
        from utils.danger_calc import calculate_danger_score, classify_zone, get_zone_color

        m2 = folium.Map(location=DEFAULT_CENTER, zoom_start=14, tiles="CartoDB dark_matter")

        if not df.empty and show_heatmap:
            heat_data = [[r["latitude"], r["longitude"], r["danger_score"]] for _, r in df.iterrows()]
            HeatMap(heat_data, min_opacity=0.35, radius=40, blur=25,
                    gradient={0.2:"blue", 0.45:"lime", 0.7:"orange", 1.0:"red"}).add_to(m2)

        if not df.empty:
            for _, row in df.iterrows():
                zone = classify_zone(row["danger_score"])
                c = get_zone_color(zone)
                folium.Circle([row["latitude"], row["longitude"]],
                              radius=55 + int(row["danger_score"] * 10),
                              color=c, fill=True, fill_color=c, fill_opacity=0.2, weight=1).add_to(m2)

        route_coords = st.session_state.route_coords
        folium.PolyLine(route_coords, color="#4FC3F7", weight=6, opacity=0.9, tooltip="Recommended Safe Route").add_to(m2)
        folium.Marker(route_coords[0], tooltip="🚶 Start",
                      icon=folium.Icon(color="blue", icon="home", prefix="glyphicon")).add_to(m2)
        folium.Marker(route_coords[-1], tooltip="🏁 Destination",
                      icon=folium.Icon(color="green", icon="flag", prefix="glyphicon")).add_to(m2)

        st_folium(m2, width=None, height=480)


# ═══════════════════════════════════════════════
# Menu: Report Hazard
# ═══════════════════════════════════════════════
elif "Report Hazard" in menu:
    st.markdown('<div class="section-title">📢 Report a Danger Zone</div>', unsafe_allow_html=True)

    col_form, col_tip = st.columns([3, 2])

    with col_form:
        st.markdown("""
        <div style="background:rgba(13,27,62,0.7);border:1px solid rgba(79,195,247,0.2);
                    border-radius:12px;padding:24px;">
        """, unsafe_allow_html=True)

        with st.form("report_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                lat = st.number_input("Latitude", value=35.8242, format="%.4f",
                                       min_value=35.75, max_value=35.90)
            with c2:
                lon = st.number_input("Longitude", value=127.1480, format="%.4f",
                                       min_value=127.05, max_value=127.22)

            location_name = st.text_input("Location Name (e.g., Alley near Nambu Market, Wansan-gu)")
            category = st.selectbox("Hazard Type", CATEGORIES)
            description = st.text_area("Detailed Description", placeholder="Describe the hazardous situation in detail...", height=100)
            severity = st.slider("Severity", 1, 5, 3,
                                  help="1 = Slightly uneasy, 3 = Concerning, 5 = Very dangerous")

            severity_labels = {1:"😐 Slightly Uneasy", 2:"😟 Uneasy", 3:"😰 Quite Risky", 4:"😱 Very Dangerous", 5:"🚨 Extremely Dangerous"}
            st.markdown(f"<div style='color:#F6AD55;font-size:0.9rem;'>Selected: {severity_labels[severity]}</div>",
                        unsafe_allow_html=True)

            submitted = st.form_submit_button("📢 Submit Report", use_container_width=True, type="primary")

            if submitted:
                if not location_name.strip():
                    st.markdown('<div class="alert-box alert-warning">⚠ Please enter a location name.</div>', unsafe_allow_html=True)
                elif not description.strip():
                    st.markdown('<div class="alert-box alert-warning">⚠ Please enter a description.</div>', unsafe_allow_html=True)
                else:
                    ok = save_report(lat, lon, category, description, severity, location_name)
                    if ok:
                        st.markdown('<div class="alert-box alert-success">✅ Your report has been submitted successfully. Thank you for helping keep the community safe!</div>',
                                    unsafe_allow_html=True)
                        st.balloons()
                    else:
                        st.markdown('<div class="alert-box alert-danger">❌ An error occurred while saving your report.</div>', unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    with col_tip:
        st.markdown("""
        <div style="background:rgba(13,27,62,0.6);border:1px solid rgba(79,195,247,0.2);
                    border-radius:12px;padding:20px 22px;">
            <div style="color:#4FC3F7;font-weight:700;font-size:1rem;margin-bottom:16px;">💡 Reporting Guide</div>

            <div style="margin-bottom:14px;">
                <div style="color:#F6AD55;font-size:0.85rem;font-weight:600;margin-bottom:4px;">📍 How to Find Coordinates</div>
                <div style="color:#90CAF9;font-size:0.82rem;">
                    Right-click any location on Google Maps to see<br>its latitude and longitude.
                </div>
            </div>

            <div style="margin-bottom:14px;">
                <div style="color:#F6AD55;font-size:0.85rem;font-weight:600;margin-bottom:4px;">🏷 Hazard Type Guide</div>
                <div style="color:#90CAF9;font-size:0.82rem;">
                    • <b>Crime Incident</b>: An actual past crime occurred<br>
                    • <b>Intoxicated Persons</b>: Frequent intoxicated individuals<br>
                    • <b>Poor Lighting</b>: Broken or missing street lights<br>
                    • <b>Narrow Alley</b>: Quiet, low-traffic side street<br>
                    • <b>No CCTV</b>: A surveillance blind spot
                </div>
            </div>

            <div>
                <div style="color:#F6AD55;font-size:0.85rem;font-weight:600;margin-bottom:4px;">⚡ Severity Guide</div>
                <div style="color:#90CAF9;font-size:0.82rem;">
                    Level 1: Slightly uneasy feeling<br>
                    Level 3: Uncomfortable walking alone<br>
                    Level 5: Requires immediate attention
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Preview map of common coordinates
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div style="color:#607D8B;font-size:0.8rem;margin-bottom:6px;">📌 Major Coordinates in Jeonju City</div>', unsafe_allow_html=True)
        coord_df = pd.DataFrame({
            "Location": ["Jeonju Hanok Village", "Jeonju Station", "Nambu Market", "Jeonju Bus Terminal", "Deokjin Park"],
            "Latitude": [35.8157, 35.8447, 35.8123, 35.8512, 35.8458],
            "Longitude": [127.1530, 127.1148, 127.1457, 127.1278, 127.1502],
        })
        st.dataframe(coord_df, use_container_width=True, hide_index=True)


# ═══════════════════════════════════════════════
# Menu: Statistics
# ═══════════════════════════════════════════════
elif "Statistics" in menu:
    st.markdown('<div class="section-title">📊 Statistics & Analysis</div>', unsafe_allow_html=True)

    if df.empty:
        st.markdown('<div class="alert-box alert-info">No data available. Please submit a report first.</div>', unsafe_allow_html=True)
    else:
        df["zone"] = df["danger_score"].apply(classify_zone)
        df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour

        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown('<div style="color:#90CAF9;font-size:0.9rem;font-weight:600;margin-bottom:10px;">🏷 Reports by Category</div>', unsafe_allow_html=True)
            cat_data = df["category"].value_counts().reset_index()
            cat_data.columns = ["Category", "Count"]
            st.bar_chart(cat_data.set_index("Category"), color="#4FC3F7")

        with col_b:
            st.markdown('<div style="color:#90CAF9;font-size:0.9rem;font-weight:600;margin-bottom:10px;">⚡ Danger Score Distribution</div>', unsafe_allow_html=True)
            score_bins = pd.cut(df["danger_score"], bins=[0,2,4,6,8,10],
                                labels=["0-2","2-4","4-6","6-8","8-10"])
            dist_data = score_bins.value_counts().sort_index().reset_index()
            dist_data.columns = ["Score Range", "Count"]
            st.bar_chart(dist_data.set_index("Score Range"), color="#F6AD55")

        st.markdown("<br>", unsafe_allow_html=True)
        col_c, col_d = st.columns(2)

        with col_c:
            st.markdown('<div style="color:#90CAF9;font-size:0.9rem;font-weight:600;margin-bottom:10px;">🕐 Reports by Hour of Day</div>', unsafe_allow_html=True)
            hour_data = df["hour"].value_counts().sort_index().reset_index()
            hour_data.columns = ["Hour", "Count"]
            st.bar_chart(hour_data.set_index("Hour"), color="#FC8181")

        with col_d:
            st.markdown('<div style="color:#90CAF9;font-size:0.9rem;font-weight:600;margin-bottom:10px;">📋 Zone Classification Summary</div>', unsafe_allow_html=True)
            zone_data = df["zone"].value_counts().reset_index()
            zone_data.columns = ["Zone", "Count"]
            st.dataframe(zone_data, use_container_width=True, hide_index=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="section-title">📋 Top 5 Highest-Risk Reports</div>', unsafe_allow_html=True)
        top5 = df.nlargest(5, "danger_score")[["location_name","category","description","danger_score","zone"]].copy()
        top5.columns = ["Location","Type","Description","Danger Score","Zone"]
        top5["Danger Score"] = top5["Danger Score"].round(2)
        st.dataframe(top5, use_container_width=True, hide_index=True)


# ═══════════════════════════════════════════════
# Menu: Report List
# ═══════════════════════════════════════════════
elif "Report List" in menu:
    st.markdown('<div class="section-title">📋 All Reports</div>', unsafe_allow_html=True)

    if df.empty:
        st.markdown('<div class="alert-box alert-info">No report data available.</div>', unsafe_allow_html=True)
    else:
        # Filters
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            filter_cat = st.multiselect("Filter by Category", CATEGORIES, default=CATEGORIES)
        with col_f2:
            filter_zone = st.multiselect("Filter by Zone", ["Danger","Caution","Safe"], default=["Danger","Caution","Safe"])

        df_show = df.copy()
        df_show["zone"] = df_show["danger_score"].apply(classify_zone)
        df_show = df_show[df_show["category"].isin(filter_cat) & df_show["zone"].isin(filter_zone)]

        display_cols = ["id","location_name","category","description","danger_score","zone","timestamp"]
        df_display = df_show[display_cols].copy()
        df_display.columns = ["ID","Location","Type","Description","Danger Score","Zone","Reported At"]
        df_display["Danger Score"] = df_display["Danger Score"].round(2)
        df_display["Reported At"] = df_display["Reported At"].astype(str).str[:16]

        st.dataframe(df_display, use_container_width=True, hide_index=True, height=400)

        # Delete function
        st.markdown("<br>", unsafe_allow_html=True)
        col_del1, col_del2 = st.columns([1, 3])
        with col_del1:
            del_id = st.number_input("Report ID to Delete", min_value=1, step=1)
        with col_del2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🗑 Delete Report"):
                if delete_report(int(del_id)):
                    st.success(f"Report ID {del_id} has been deleted.")
                    st.rerun()
                else:
                    st.error("Delete failed. Please check the ID.")

        # CSV download
        csv_data = df_display.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="⬇ Download CSV",
            data=csv_data,
            file_name="danger_reports.csv",
            mime="text/csv",
        )
