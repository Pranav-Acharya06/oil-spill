import math
import numpy as np
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Tuple, Optional
from scipy.spatial import ConvexHull
from backend.modules.module_b_drift.lagrangian_engine import lagrangian_engine

class DriftHindcaster:
    """
    Backward Lagrangian Particle Hindcaster:
    Traces detected oil spill particles backward in time to reconstruct the release space-time window.
    """

    def generate_seed_particles(
        self,
        centroid_lat: float,
        centroid_lon: float,
        area_sqkm: float = 1.0,
        num_particles: int = 80
    ) -> List[Tuple[float, float]]:
        """
        Seeds particles normally distributed across the detected spill slick footprint.
        """
        # Approx radius in km from area: r = sqrt(Area / pi)
        radius_km = math.sqrt(max(0.1, area_sqkm) / math.pi)
        sigma_lat = radius_km / 111.0
        sigma_lon = radius_km / (111.0 * max(0.1, math.cos(math.radians(centroid_lat))))

        particles = []
        for _ in range(num_particles):
            p_lat = float(np.random.normal(centroid_lat, sigma_lat * 0.75))
            p_lon = float(np.random.normal(centroid_lon, sigma_lon * 0.75))
            particles.append((p_lat, p_lon))
        return particles

    @staticmethod
    def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Returns great-circle distance in km between two lat/lon points."""
        import math
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) ** 2)
        return R * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    def run_hindcast(
        self,
        start_time_iso: str,
        spill_centroid: Dict[str, float],
        spill_area_sqkm: float,
        ocean_data: Dict[str, Any],
        wind_data: Dict[str, Any],
        hindcast_hours: float = 4.0,
        time_step_minutes: float = 10.0,
        num_particles: int = 80,
        estimated_age_hours: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Executes backward Lagrangian integration from t0 back to t0 - hindcast_hours.
        """
        ts = start_time_iso[:-1] + "+00:00" if start_time_iso.endswith("Z") else start_time_iso
        t0 = datetime.fromisoformat(ts)
        dt_seconds = - (time_step_minutes * 60.0) # Negative for backward run
        num_steps = int((hindcast_hours * 60.0) / time_step_minutes)

        c_lat = spill_centroid["latitude"]
        c_lon = spill_centroid["longitude"]

        # Initial particle positions at t0
        current_particles = self.generate_seed_particles(c_lat, c_lon, spill_area_sqkm, num_particles)
        
        # Track history per particle
        particle_tracks = {i: [{"time": t0.isoformat(), "lat": p[0], "lon": p[1]}] for i, p in enumerate(current_particles)}

        # Cluster trajectory timeline
        timeline = []
        current_time = t0

        for step in range(num_steps):
            t_iso = current_time.isoformat()
            
            # Compute cluster stats at current timestep
            lats = [p[0] for p in current_particles]
            lons = [p[1] for p in current_particles]
            mean_lat = float(np.mean(lats))
            mean_lon = float(np.mean(lons))
            
            # Spread in km
            std_lat_km = float(np.std(lats) * 111.0)
            std_lon_km = float(np.std(lons) * 111.0 * math.cos(math.radians(mean_lat)))
            spread_radius_km = round(math.sqrt(std_lat_km ** 2 + std_lon_km ** 2), 3)

            # Compute Convex Hull for cluster polygon
            hull_coords = []
            if len(current_particles) >= 4:
                pts = np.array([[p[1], p[0]] for p in current_particles]) # [lon, lat]
                try:
                    hull = ConvexHull(pts)
                    hull_coords = [[round(float(pts[v, 0]), 6), round(float(pts[v, 1]), 6)] for v in hull.vertices]
                    hull_coords.append(hull_coords[0]) # Close loop
                except Exception:
                    hull_coords = []

            timeline.append({
                "step": step,
                "timestamp": t_iso,
                "hours_before_sar": round(step * (time_step_minutes / 60.0), 2),
                "centroid": {"latitude": round(mean_lat, 6), "longitude": round(mean_lon, 6)},
                "spread_radius_km": spread_radius_km,
                "convex_hull": hull_coords
            })

            # Advance all particles backward by dt_seconds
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

        # Identify Origin Window based on estimated age (default ~ 2.5 hours prior)
        target_age = estimated_age_hours if estimated_age_hours is not None else 2.5
        target_age = min(target_age, hindcast_hours)

        # Find closest step to target origin age
        origin_step_idx = int(round((target_age * 60.0) / time_step_minutes))
        origin_step_idx = min(origin_step_idx, len(timeline) - 1)
        origin_snapshot = timeline[origin_step_idx]

        origin_dt = datetime.fromisoformat(origin_snapshot["timestamp"])
        origin_window_start = (origin_dt - timedelta(minutes=45)).isoformat()
        origin_window_end = (origin_dt + timedelta(minutes=45)).isoformat()

        # Origin bounding search envelope
        orig_lat = origin_snapshot["centroid"]["latitude"]
        orig_lon = origin_snapshot["centroid"]["longitude"]
        # Sparse AIS observations require a practical minimum envelope for
        # downstream candidate retrieval.
        # Retain enough spatial context for sparse AIS sampling and busy lanes.
        search_radius_km = max(100.0, origin_snapshot["spread_radius_km"] * 2.2 + 2.5)

        # ------------------------------------------------------------------ #
        # Ensemble statistics — replace hardcoded UI fallbacks                #
        # ------------------------------------------------------------------ #

        # 1. Net Hindcast Displacement: Haversine from detected slick centroid
        #    to reconstructed release origin centroid.
        drift_distance_km = round(
            self._haversine(c_lat, c_lon, orig_lat, orig_lon), 2
        )

        # 2. Particle spread at t0 (step 0) — the seeding radius at observation time.
        spread_at_t0 = timeline[0]["spread_radius_km"] if timeline else 0.0

        # 3. Particle spread at origin snapshot — uncertainty radius.
        spread_at_origin = origin_snapshot["spread_radius_km"]

        # 4. Particle Convergence %: fractional reduction in ensemble spread
        #    going backward (higher = particles converged toward a single point).
        #    Definition: (1 - spread_origin / spread_t0) * 100, clamped [0, 100].
        #    If spread_t0 == 0 (perfectly collocated seed) we return 0 to avoid
        #    division by zero and acknowledge no meaningful convergence signal.
        if spread_at_t0 > 1e-6:
            convergence_pct = round(
                max(0.0, min(100.0, (1.0 - spread_at_origin / spread_at_t0) * 100.0)), 1
            )
        else:
            convergence_pct = 0.0

        origin_window = {
            "estimated_origin_time": origin_snapshot["timestamp"],
            "origin_time_window_start": origin_window_start,
            "origin_time_window_end": origin_window_end,
            "origin_centroid": {"latitude": orig_lat, "longitude": orig_lon},
            "search_radius_km": round(search_radius_km, 2),
            "drift_duration_hours": round(origin_snapshot["hours_before_sar"], 2),
            "origin_uncertainty_polygon": origin_snapshot["convex_hull"],
            # Real computed ensemble statistics (no hardcoded fallbacks)
            "drift_distance_km": drift_distance_km,
            "particle_convergence_pct": convergence_pct,
            "particle_spread_km": round(spread_at_origin, 2),
        }

        # Convert particle trajectories to simplified GeoJSON lines for UI visualization
        features = []
        # Sample 25 representative particle tracks for rendering
        sample_indices = np.linspace(0, num_particles - 1, min(25, num_particles), dtype=int)
        for idx in sample_indices:
            coords = [[p["lon"], p["lat"]] for p in particle_tracks[idx]]
            features.append({
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": coords},
                "properties": {"particle_id": int(idx)}
            })

        return {
            "status": "SUCCESS",
            "origin_window": origin_window,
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

drift_hindcaster = DriftHindcaster()
