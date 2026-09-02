import math
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
from scipy.spatial import ConvexHull
from backend.modules.module_b_drift.lagrangian_engine import lagrangian_engine

class DriftForecaster:
    """
    Forward Lagrangian Particle Forecaster:
    Simulates future spill trajectory, spreading dispersion, and shoreline impact risk.
    """

    def run_forecast(
        self,
        start_time_iso: str,
        spill_centroid: Dict[str, float],
        spill_area_sqkm: float,
        ocean_data: Dict[str, Any],
        wind_data: Dict[str, Any],
        forecast_hours: float = 18.0,
        time_step_minutes: float = 20.0,
        num_particles: int = 60
    ) -> Dict[str, Any]:
        ts = start_time_iso[:-1] + "+00:00" if start_time_iso.endswith("Z") else start_time_iso
        t0 = datetime.fromisoformat(ts)
        dt_seconds = time_step_minutes * 60.0 # Positive for forward run
        num_steps = int((forecast_hours * 60.0) / time_step_minutes)

        c_lat = spill_centroid["latitude"]
        c_lon = spill_centroid["longitude"]

        radius_km = math.sqrt(max(0.1, spill_area_sqkm) / math.pi)
        sigma_lat = radius_km / 111.0
        sigma_lon = radius_km / (111.0 * max(0.1, math.cos(math.radians(c_lat))))

        current_particles = [
            (float(np.random.normal(c_lat, sigma_lat * 0.6)), float(np.random.normal(c_lon, sigma_lon * 0.6)))
            for _ in range(num_particles)
        ]

        particle_tracks = {i: [{"time": t0.isoformat(), "lat": p[0], "lon": p[1]}] for i, p in enumerate(current_particles)}
        timeline = []
        current_time = t0

        for step in range(num_steps):
            t_iso = current_time.isoformat()
            lats = [p[0] for p in current_particles]
            lons = [p[1] for p in current_particles]
            mean_lat = float(np.mean(lats))
            mean_lon = float(np.mean(lons))

            std_lat_km = float(np.std(lats) * 111.0)
            std_lon_km = float(np.std(lons) * 111.0 * math.cos(math.radians(mean_lat)))
            spread_radius_km = round(math.sqrt(std_lat_km ** 2 + std_lon_km ** 2), 3)

            # Plume dispersion envelope (Convex Hull)
            hull_coords = []
            if len(current_particles) >= 4:
                pts = np.array([[p[1], p[0]] for p in current_particles])
                try:
                    hull = ConvexHull(pts)
                    hull_coords = [[round(float(pts[v, 0]), 6), round(float(pts[v, 1]), 6)] for v in hull.vertices]
                    hull_coords.append(hull_coords[0])
                except Exception:
                    hull_coords = []

            timeline.append({
                "step": step,
                "timestamp": t_iso,
                "hours_since_sar": round(step * (time_step_minutes / 60.0), 2),
                "centroid": {"latitude": round(mean_lat, 6), "longitude": round(mean_lon, 6)},
                "spread_radius_km": spread_radius_km,
                "dispersion_polygon": hull_coords
            })

            # Advance particles forward
            next_particles = []
            for i, (p_lat, p_lon) in enumerate(current_particles):
                new_lat, new_lon = lagrangian_engine.step_particle(
                    lat=p_lat,
                    lon=p_lon,
                    timestamp_iso=t_iso,
                    dt_seconds=dt_seconds,
                    ocean_data=ocean_data,
                    wind_data=wind_data,
                    include_diffusion=True
                )
                next_particles.append((new_lat, new_lon))
                particle_tracks[i].append({
                    "time": (current_time + timedelta(seconds=dt_seconds)).isoformat(),
                    "lat": new_lat,
                    "lon": new_lon
                })

            current_particles = next_particles
            current_time += timedelta(seconds=dt_seconds)

        # Build GeoJSON
        features = []
        sample_indices = np.linspace(0, num_particles - 1, min(20, num_particles), dtype=int)
        for idx in sample_indices:
            coords = [[p["lon"], p["lat"]] for p in particle_tracks[idx]]
            features.append({
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": coords},
                "properties": {"particle_id": int(idx)}
            })

        return {
            "status": "SUCCESS",
            "forecast_duration_hours": forecast_hours,
            "particles": [
                {"particle_id": int(i), "trajectory": track}
                for i, track in particle_tracks.items()
            ],
            "timeline": timeline,
            "trajectory_geojson": {
                "type": "FeatureCollection",
                "features": features
            }
        }

drift_forecaster = DriftForecaster()
