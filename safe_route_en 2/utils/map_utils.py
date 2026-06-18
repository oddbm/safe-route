import folium
from folium.plugins import HeatMap, MarkerCluster
import pandas as pd
from utils.danger_calc import calculate_danger_score, classify_zone, get_zone_color, haversine
import math

# Map center (Jeonju City, Jeollabuk-do)
DEFAULT_CENTER = [35.8242, 127.1480]

def build_base_map(center=DEFAULT_CENTER, zoom=14) -> folium.Map:
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles="CartoDB dark_matter",  # Dark theme fits the night-safety topic
    )
    return m


def add_danger_markers(m: folium.Map, df: pd.DataFrame) -> folium.Map:
    """Add danger report markers to the map."""
    if df.empty:
        return m

    scored = calculate_danger_score(df)
    cluster = MarkerCluster(name="Danger Report Cluster").add_to(m)

    for _, row in scored.iterrows():
        zone = classify_zone(row["danger_score"])
        color = get_zone_color(zone)

        icon_map = {"Danger": "exclamation-sign", "Caution": "warning-sign", "Safe": "info-sign"}
        icon_color_map = {"Danger": "red", "Caution": "orange", "Safe": "green"}

        popup_html = f"""
        <div style="font-family: Arial, sans-serif; min-width:180px;">
            <b style="color:{color}; font-size:14px;">⚠ {zone} Zone</b><br>
            <hr style="margin:4px 0">
            <b>📍 Location:</b> {row.get('location_name','Unknown')}<br>
            <b>🏷 Type:</b> {row['category']}<br>
            <b>📝 Description:</b> {row['description']}<br>
            <b>⚡ Danger Score:</b> {row['danger_score']:.1f}/10<br>
            <b>🕐 Reported At:</b> {str(row['timestamp'])[:16]}
        </div>
        """

        folium.Marker(
            location=[row["latitude"], row["longitude"]],
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{zone}: {row['category']} ({row['danger_score']:.1f} pts)",
            icon=folium.Icon(
                color=icon_color_map[zone],
                icon=icon_map[zone],
                prefix="glyphicon",
            ),
        ).add_to(cluster)

    return m


def add_heatmap(m: folium.Map, df: pd.DataFrame) -> folium.Map:
    """Add a danger-score heatmap layer."""
    if df.empty:
        return m

    scored = calculate_danger_score(df)
    heat_data = [
        [row["latitude"], row["longitude"], row["danger_score"]]
        for _, row in scored.iterrows()
    ]

    HeatMap(
        heat_data,
        name="Danger Heatmap",
        min_opacity=0.4,
        max_zoom=18,
        radius=40,
        blur=25,
        gradient={0.2: "blue", 0.45: "lime", 0.7: "orange", 1.0: "red"},
    ).add_to(m)

    return m


def add_danger_circles(m: folium.Map, df: pd.DataFrame) -> folium.Map:
    """Draw radius circles sized by danger score."""
    if df.empty:
        return m

    scored = calculate_danger_score(df)

    for _, row in scored.iterrows():
        zone = classify_zone(row["danger_score"])
        color = get_zone_color(zone)
        radius = 50 + int(row["danger_score"] * 15)  # Radius scales with danger score

        folium.Circle(
            location=[row["latitude"], row["longitude"]],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.25,
            weight=1,
        ).add_to(m)

    return m


def add_route(m: folium.Map, route_coords: list, label: str = "Recommended Route", color: str = "#4FC3F7") -> folium.Map:
    """Add a route line plus start/end markers to the map."""
    if len(route_coords) < 2:
        return m

    folium.PolyLine(
        locations=route_coords,
        color=color,
        weight=5,
        opacity=0.85,
        tooltip=label,
        dash_array=None,
    ).add_to(m)

    # Start point
    folium.Marker(
        location=route_coords[0],
        tooltip="🚶 Start",
        icon=folium.Icon(color="blue", icon="home", prefix="glyphicon"),
    ).add_to(m)

    # End point
    folium.Marker(
        location=route_coords[-1],
        tooltip="🏁 Destination",
        icon=folium.Icon(color="green", icon="flag", prefix="glyphicon"),
    ).add_to(m)

    return m


def add_legend(m: folium.Map) -> folium.Map:
    """Add a legend to the map."""
    legend_html = """
    <div style="
        position: fixed; bottom: 30px; left: 30px; z-index: 1000;
        background: rgba(20,20,30,0.92); border-radius: 10px;
        padding: 14px 18px; color: white;
        font-family: Arial, sans-serif;
        box-shadow: 0 4px 12px rgba(0,0,0,0.5);
        border: 1px solid rgba(255,255,255,0.15);
        font-size: 13px; line-height: 1.8;
    ">
        <b style="font-size:14px;">🗺 Danger Level Legend</b><br>
        <span style="color:#E53E3E;">●</span> Danger Zone (7.0+ pts)<br>
        <span style="color:#ED8936;">●</span> Caution Zone (4.0-6.9 pts)<br>
        <span style="color:#38A169;">●</span> Safe Zone (under 4.0 pts)<br>
        <hr style="border-color:rgba(255,255,255,0.2); margin:6px 0">
        <span style="color:#4FC3F7;">━━</span> Recommended Route
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    return m


def generate_full_map(df: pd.DataFrame, route_coords: list = None) -> folium.Map:
    """Generate the complete map."""
    m = build_base_map()
    m = add_heatmap(m, df)
    m = add_danger_circles(m, df)
    m = add_danger_markers(m, df)

    if route_coords and len(route_coords) >= 2:
        m = add_route(m, route_coords)

    m = add_legend(m)
    folium.LayerControl(collapsed=False).add_to(m)
    return m


def interpolate_route(start: list, end: list, n_points: int = 8) -> list:
    """Linearly interpolate waypoints between start and end (for demo purposes)."""
    lats = [start[0] + (end[0] - start[0]) * i / (n_points - 1) for i in range(n_points)]
    lons = [start[1] + (end[1] - start[1]) * i / (n_points - 1) for i in range(n_points)]
    return list(zip(lats, lons))


def find_safe_route(start: list, end: list, df: pd.DataFrame):
    """
    Simple safe-route search algorithm.
    Compares a direct route against several detour routes (avoiding danger zones)
    and returns the safest one.
    """
    from utils.danger_calc import get_route_risk

    # Route 1: direct path
    direct = interpolate_route(start, end, 10)
    direct_risk = get_route_risk(direct, df)

    # Routes 2-5: detour paths (midpoint shifted in different directions)
    mid_lat = (start[0] + end[0]) / 2
    mid_lon = (start[1] + end[1]) / 2
    offsets = [
        (0.005, 0.003),
        (-0.005, 0.003),
        (0.003, -0.005),
        (-0.003, -0.005),
    ]

    best_route = direct
    best_risk = direct_risk
    all_routes = [{"label": "Direct Route", "coords": direct, "risk": direct_risk}]

    for i, (dlat, dlon) in enumerate(offsets, 1):
        via = [mid_lat + dlat, mid_lon + dlon]
        route = interpolate_route(start, via, 5) + interpolate_route(via, end, 5)
        risk = get_route_risk(route, df)
        all_routes.append({"label": f"Detour Route {i}", "coords": route, "risk": risk})
        if risk < best_risk:
            best_risk = risk
            best_route = route

    return best_route, best_risk, all_routes
