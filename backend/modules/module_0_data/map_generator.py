"""
Python Map Generator (Folium & Pydeck Integration)
===================================================
Generates high-performance, interactive geospatial maps directly using Python
libraries (Folium / Pydeck) for SAR oil spills, Lagrangian drift trajectories,
and AIS vessel tracking.
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any, List
import folium
from folium.plugins import MeasureControl, Fullscreen
from backend.core.config import settings


class PythonMapGenerator:
    """
    Renders interactive tactical maritime maps using Python Folium / Pydeck.
    """

    def __init__(self, cases_root: Optional[Path] = None):
        self.cases_root = cases_root or settings.CASES_ROOT

    def generate_folium_map(
        self,
        case_id: str,
        show_spill: bool = True,
        show_origin: bool = True,
        show_particles: bool = True,
        show_ais: bool = True,
        selected_mmsi: Optional[int] = None
    ) -> str:
        """
        Builds a dark nautical Folium map for the specified case and returns the full HTML string.
        """
        case_dir = self.cases_root / case_id
        manifest_file = case_dir / "manifest.json"
        
        bbox = [18.7, 72.2, 19.3, 72.85]
        case_name = case_id
        if manifest_file.exists():
            try:
                with open(manifest_file, "r", encoding="utf-8") as f:
                    m = json.load(f)
                    bbox = m.get("bbox", bbox)
                    case_name = m.get("name", case_id)
            except Exception:
                pass

        center_lat = (bbox[0] + bbox[2]) / 2.0
        center_lon = (bbox[1] + bbox[3]) / 2.0

        # Free dark nautical tile — Stadia Alidade Smooth Dark (no API key required).
        # Docs: https://docs.stadiamaps.com/map-styles/alidade-smooth-dark/
        tile_url = "https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png"
        attribution = (
            '&copy; <a href="https://www.stadiamaps.com/" target="_blank">Stadia Maps</a> '
            '&copy; <a href="https://openmaptiles.org/" target="_blank">OpenMapTiles</a> '
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        )

        # Create dark Folium map
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=9,
            tiles=tile_url,
            attr=attribution,
            control_scale=True,
            prefer_canvas=True
        )

        # Additional free layer options in the layer switcher
        # OSM Standard (light, useful for reference)
        folium.TileLayer(
            tiles="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
            attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
            name="OpenStreetMap",
            overlay=False,
            control=True,
            show=False
        ).add_to(m)

        # Esri World Imagery (free satellite, no key needed)
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr='Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community',
            name="Esri Satellite",
            overlay=False,
            control=True,
            show=False
        ).add_to(m)


        # Plugins
        Fullscreen(position="topright").add_to(m)
        MeasureControl(position="topright", primary_length_unit="kilometers").add_to(m)

        # 1. Spill Polygons Layer
        if show_spill:
            spill_geojson_file = case_dir / "sar" / "spill_polygons.geojson"
            if spill_geojson_file.exists():
                try:
                    with open(spill_geojson_file, "r", encoding="utf-8") as f:
                        spill_data = json.load(f)

                    features = spill_data.get("features", [])
                    if features:
                        spill_group = folium.FeatureGroup(name="SAR Spill Polygons", show=True)

                        def style_fn(feature):
                            return {
                                "fillColor": "#ff2a2a",
                                "color": "#ff5555",
                                "weight": 2,
                                "fillOpacity": 0.65
                            }

                        def highlight_fn(feature):
                            return {
                                "fillColor": "#ff0000",
                                "color": "#ffffff",
                                "weight": 3,
                                "fillOpacity": 0.85
                            }

                        geojson_layer = folium.GeoJson(
                            spill_data,
                            name="SAR Detected Slicks",
                            style_function=style_fn,
                            highlight_function=highlight_fn,
                            tooltip=folium.GeoJsonTooltip(
                                fields=["area_sqkm", "perimeter_km", "elongation_ratio"],
                                aliases=["Area (km²):", "Perimeter (km):", "Elongation:"],
                                localize=True
                            )
                        )
                        geojson_layer.add_to(spill_group)
                        spill_group.add_to(m)
                except Exception as e:
                    print(f"Error loading spill geojson: {e}")

        # 2. Origin Window Layer
        if show_origin:
            origin_file = case_dir / "hindcast" / "origin_window.json"
            if origin_file.exists():
                try:
                    with open(origin_file, "r", encoding="utf-8") as f:
                        orig = json.load(f)

                    centroid = orig.get("origin_centroid", {})
                    c_lat = centroid.get("latitude")
                    c_lon = centroid.get("longitude")
                    radius_km = orig.get("search_radius_km", 15.0)

                    if c_lat is not None and c_lon is not None:
                        origin_group = folium.FeatureGroup(name="Release Origin Envelope", show=True)

                        # Search Buffer Circle
                        folium.Circle(
                            location=[c_lat, c_lon],
                            radius=radius_km * 1000.0,
                            color="#00e5ff",
                            fill=True,
                            fill_color="#00e5ff",
                            fill_opacity=0.15,
                            weight=2,
                            dash_array="6, 6",
                            popup=f"<b>Reconstructed Origin</b><br>Centroid: {c_lat:.4f}°N, {c_lon:.4f}°E<br>Search Radius: {radius_km} km<br>Peak Time: {orig.get('estimated_origin_time')}",
                            tooltip="Estimated Spill Release Origin Envelope"
                        ).add_to(origin_group)

                        # Centroid Marker
                        folium.CircleMarker(
                            location=[c_lat, c_lon],
                            radius=6,
                            color="#ffffff",
                            fill=True,
                            fill_color="#00e5ff",
                            fill_opacity=1.0,
                            weight=2,
                            tooltip="Origin Centroid"
                        ).add_to(origin_group)

                        origin_group.add_to(m)
                except Exception as e:
                    print(f"Error loading origin window: {e}")

        # 3. Hindcast / Forecast Particles
        if show_particles:
            hindcast_file = case_dir / "hindcast" / "hindcast_trajectories.json"
            if hindcast_file.exists():
                try:
                    with open(hindcast_file, "r", encoding="utf-8") as f:
                        hind_data = json.load(f)

                    particles = hind_data.get("particles", [])
                    if particles:
                        particle_group = folium.FeatureGroup(name="Lagrangian Hindcast Particles (-Δt)", show=True)
                        
                        # Plot sample trajectories
                        for p in particles[::2]:  # sample every 2nd for performance
                            traj = p.get("trajectory", [])
                            coords = [
                                [pt.get("latitude", pt.get("lat")), pt.get("longitude", pt.get("lon"))]
                                for pt in traj
                                if (pt.get("latitude") is not None or pt.get("lat") is not None)
                                and (pt.get("longitude") is not None or pt.get("lon") is not None)
                            ]
                            if len(coords) >= 2:
                                folium.PolyLine(
                                    coords,
                                    color="#00daf3",
                                    weight=1.5,
                                    opacity=0.6,
                                    tooltip="Hindcast Drift Path"
                                ).add_to(particle_group)

                        particle_group.add_to(m)
                except Exception as e:
                    print(f"Error loading hindcast particles: {e}")

            forecast_file = case_dir / "hindcast" / "forecast_trajectories.json"
            if forecast_file.exists():
                try:
                    with open(forecast_file, "r", encoding="utf-8") as f:
                        fore_data = json.load(f)

                    f_particles = fore_data.get("particles", [])
                    if f_particles:
                        forecast_group = folium.FeatureGroup(name="Forward Forecast Particles (+Δt)", show=True)
                        for p in f_particles[::2]:
                            traj = p.get("trajectory", [])
                            coords = [
                                [pt.get("latitude", pt.get("lat")), pt.get("longitude", pt.get("lon"))]
                                for pt in traj
                                if (pt.get("latitude") is not None or pt.get("lat") is not None)
                                and (pt.get("longitude") is not None or pt.get("lon") is not None)
                            ]
                            if len(coords) >= 2:
                                folium.PolyLine(
                                    coords,
                                    color="#f59e0b",
                                    weight=1.5,
                                    opacity=0.7,
                                    dash_array="5, 5",
                                    tooltip="Forward Forecast Trajectory"
                                ).add_to(forecast_group)

                        forecast_group.add_to(m)
                except Exception as e:
                    print(f"Error loading forecast particles: {e}")

        # 4. AIS Vessel Tracks
        if show_ais:
            ais_file = case_dir / "ais" / "vessel_tracks.json"
            if ais_file.exists():
                try:
                    with open(ais_file, "r", encoding="utf-8") as f:
                        tracks_geojson = json.load(f)

                    features = tracks_geojson.get("features", [])
                    ais_group = folium.FeatureGroup(name="AIS Vessel Trajectories", show=True)

                    for feat in features:
                        props = feat.get("properties", {})
                        geom = feat.get("geometry", {})
                        mmsi = props.get("mmsi")
                        name = props.get("vessel_name", f"MMSI {mmsi}")
                        vtype = props.get("vessel_type", "Vessel")
                        is_selected = (selected_mmsi is not None and mmsi == selected_mmsi) or props.get("is_suspect_seed", False)

                        if geom.get("type") == "LineString":
                            coords = geom.get("coordinates", [])
                            # GeoJSON is [lon, lat], folium needs [lat, lon]
                            lat_lons = [[c[1], c[0]] for c in coords]

                            color = "#ff0055" if is_selected else "#38bdf8"
                            weight = 4 if is_selected else 2
                            opacity = 0.95 if is_selected else 0.6

                            popup_html = f"""
                            <div style="font-family: sans-serif; font-size: 11px; min-width: 160px;">
                                <b style="color: {'#e11d48' if is_selected else '#0284c7'}; font-size: 13px;">{name}</b><br>
                                <b>MMSI:</b> {mmsi}<br>
                                <b>Type:</b> {vtype}<br>
                                <b>Status:</b> {'PRIMARY SUSPECT' if is_selected else 'Transiting Vessel'}
                            </div>
                            """

                            folium.PolyLine(
                                lat_lons,
                                color=color,
                                weight=weight,
                                opacity=opacity,
                                tooltip=f"{name} ({vtype})",
                                popup=folium.Popup(popup_html, max_width=240)
                            ).add_to(ais_group)

                            # Place an anchor marker at last known point
                            if lat_lons:
                                folium.CircleMarker(
                                    location=lat_lons[-1],
                                    radius=4 if not is_selected else 6,
                                    color=color,
                                    fill=True,
                                    fill_color=color,
                                    fill_opacity=0.9,
                                    tooltip=f"{name} (Current)"
                                ).add_to(ais_group)

                    ais_group.add_to(m)
                except Exception as e:
                    print(f"Error loading AIS tracks: {e}")

        # Layer switcher
        folium.LayerControl(position="topright", collapsed=True).add_to(m)

        # Inject dark UI styles into HTML
        html = m.get_root().render()
        dark_style = """
        <style>
            html, body {
                margin: 0;
                padding: 0;
                width: 100%;
                height: 100%;
                background-color: #051424 !important;
                overflow: hidden;
            }
            .leaflet-container {
                background-color: #051424 !important;
            }
            .leaflet-control-layers {
                background: rgba(18, 33, 49, 0.9) !important;
                border: 1px solid #3b494c !important;
                color: #d4e4fa !important;
                border-radius: 4px !important;
                font-family: 'JetBrains Mono', monospace !important;
                font-size: 11px !important;
                backdrop-filter: blur(8px) !important;
            }
            .leaflet-control-layers-expanded {
                padding: 8px 12px !important;
            }
            .leaflet-popup-content-wrapper {
                background: #122131 !important;
                color: #d4e4fa !important;
                border: 1px solid #3b494c !important;
                border-radius: 4px !important;
                box-shadow: 0 4px 20px rgba(0,0,0,0.7) !important;
            }
            .leaflet-popup-tip {
                background: #122131 !important;
            }
        </style>
        """
        html = html.replace("</head>", f"{dark_style}</head>")
        return html


python_map_generator = PythonMapGenerator()
