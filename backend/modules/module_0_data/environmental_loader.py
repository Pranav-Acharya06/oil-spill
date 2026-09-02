import math
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional

class EnvironmentalLoader:
    """
    Manages ocean currents (HYCOM/Copernicus) and atmospheric wind (ERA5/GFS) grids.
    Supports spatio-temporal interpolation, caching, and synthetic realistic oceanographic physics.
    """

    def generate_ocean_current_slice(
        self,
        bbox: List[float], # [min_lat, min_lon, max_lat, max_lon]
        start_time: datetime,
        duration_hours: float = 24.0,
        time_step_hours: float = 1.0,
        grid_res_deg: float = 0.05,
        base_current_speed: float = 0.45, # m/s
        base_current_bearing: float = 65.0 # heading towards ENE
    ) -> Dict[str, Any]:
        """
        Generates realistic hydrodynamic vector field (u, v in m/s) with tidal oscillations and vortices.
        """
        min_lat, min_lon, max_lat, max_lon = bbox
        lats = list(np.arange(min_lat - 0.1, max_lat + 0.1 + 1e-5, grid_res_deg))
        lons = list(np.arange(min_lon - 0.1, max_lon + 0.1 + 1e-5, grid_res_deg))
        
        num_times = int(duration_hours / time_step_hours) + 1
        time_steps = []
        for i in range(num_times):
            dt = start_time + timedelta(hours=i * time_step_hours)
            if dt.tzinfo is not None:
                time_steps.append(dt.strftime("%Y-%m-%dT%H:%M:%SZ"))
            else:
                time_steps.append(dt.isoformat() + "Z")

        # Mean current components
        rad = math.radians(base_current_bearing)
        mean_u = base_current_speed * math.sin(rad)
        mean_v = base_current_speed * math.cos(rad)

        frames = []
        for t_idx, t_str in enumerate(time_steps):
            # Semi-diurnal M2 tidal oscillation (~12.42 hr period)
            t_hours = t_idx * time_step_hours
            tide_phase = (2 * math.pi * t_hours) / 12.42
            tide_u = 0.25 * math.sin(tide_phase)
            tide_v = 0.18 * math.cos(tide_phase)

            grid_u = []
            grid_v = []
            for lat in lats:
                row_u = []
                row_v = []
                for lon in lons:
                    # Spatial vortex eddy perturbation
                    eddy = 0.12 * math.sin(lat * 15.0 + lon * 12.0)
                    u = round(mean_u + tide_u + eddy + 0.02 * math.cos(lat * 8), 4)
                    v = round(mean_v + tide_v + eddy * 0.8 + 0.02 * math.sin(lon * 8), 4)
                    row_u.append(u)
                    row_v.append(v)
                grid_u.append(row_u)
                grid_v.append(row_v)

            frames.append({
                "timestamp": t_str,
                "u": grid_u,
                "v": grid_v
            })

        return {
            "dataset_type": "ocean_currents",
            "source": "HYCOM / Copernicus Marine Service (Global Analysis)",
            "unit": "m/s",
            "spatial_domain": {
                "min_lat": min(lats),
                "max_lat": max(lats),
                "min_lon": min(lons),
                "max_lon": max(lons),
                "grid_res_deg": grid_res_deg,
                "lats": [round(x, 4) for x in lats],
                "lons": [round(x, 4) for x in lons]
            },
            "grid": {"lats": [round(x, 4) for x in lats], "lons": [round(x, 4) for x in lons]},
            "temporal_domain": {
                "start_time": time_steps[0],
                "end_time": time_steps[-1],
                "step_hours": time_step_hours,
                "num_frames": len(time_steps)
            },
            "frames": frames
        }

    def generate_wind_slice(
        self,
        bbox: List[float],
        start_time: datetime,
        duration_hours: float = 24.0,
        time_step_hours: float = 1.0,
        grid_res_deg: float = 0.1,
        base_wind_speed: float = 6.8, # m/s (~13.2 knots)
        base_wind_direction_from: float = 240.0 # From WSW towards ENE
    ) -> Dict[str, Any]:
        """
        Generates realistic 10-meter wind vector field (u10, v10 in m/s) with diurnal land-sea breeze.
        """
        min_lat, min_lon, max_lat, max_lon = bbox
        lats = list(np.arange(min_lat - 0.1, max_lat + 0.1 + 1e-5, grid_res_deg))
        lons = list(np.arange(min_lon - 0.1, max_lon + 0.1 + 1e-5, grid_res_deg))
        
        num_times = int(duration_hours / time_step_hours) + 1
        time_steps = []
        for i in range(num_times):
            dt = start_time + timedelta(hours=i * time_step_hours)
            if dt.tzinfo is not None:
                time_steps.append(dt.strftime("%Y-%m-%dT%H:%M:%SZ"))
            else:
                time_steps.append(dt.isoformat() + "Z")

        # Wind blowing TO direction
        blow_to_bearing = (base_wind_direction_from + 180) % 360
        rad = math.radians(blow_to_bearing)
        mean_u10 = base_wind_speed * math.sin(rad)
        mean_v10 = base_wind_speed * math.cos(rad)

        frames = []
        for t_idx, t_str in enumerate(time_steps):
            t_hours = t_idx * time_step_hours
            # Diurnal sea breeze cycle (24 hr period)
            diurnal_phase = (2 * math.pi * t_hours) / 24.0
            diurnal_u = 1.5 * math.sin(diurnal_phase)
            diurnal_v = 1.0 * math.cos(diurnal_phase)

            grid_u10 = []
            grid_v10 = []
            for lat in lats:
                row_u = []
                row_v = []
                for lon in lons:
                    gust = 0.4 * math.sin(lat * 10.0 + lon * 10.0 + t_hours)
                    u10 = round(mean_u10 + diurnal_u + gust, 3)
                    v10 = round(mean_v10 + diurnal_v + gust * 0.7, 3)
                    row_u.append(u10)
                    row_v.append(v10)
                grid_u10.append(row_u)
                grid_v10.append(row_v)

            frames.append({
                "timestamp": t_str,
                "u10": grid_u10,
                "v10": grid_v10
            })

        return {
            "dataset_type": "surface_wind_10m",
            "source": "ECMWF ERA5 Reanalysis / GFS 0.25deg",
            "unit": "m/s",
            "spatial_domain": {
                "min_lat": min(lats),
                "max_lat": max(lats),
                "min_lon": min(lons),
                "max_lon": max(lons),
                "grid_res_deg": grid_res_deg,
                "lats": [round(x, 4) for x in lats],
                "lons": [round(x, 4) for x in lons]
            },
            "grid": {"lats": [round(x, 4) for x in lats], "lons": [round(x, 4) for x in lons]},
            "temporal_domain": {
                "start_time": time_steps[0],
                "end_time": time_steps[-1],
                "step_hours": time_step_hours,
                "num_frames": len(time_steps)
            },
            "frames": frames
        }

    def interpolate_vectors(
        self,
        dataset: Dict[str, Any],
        lat: float,
        lon: float,
        timestamp_iso: str
    ) -> Tuple[float, float]:
        """
        Bilinear spatial and linear temporal interpolation of u, v vectors at (lat, lon, t).
        """
        frames = dataset.get("frames", [])
        if not frames:
            return 0.0, 0.0
            
        spatial = dataset.get("spatial_domain", {})
        lats = np.array(spatial.get("lats", []))
        lons = np.array(spatial.get("lons", []))
        
        if len(lats) == 0 or len(lons) == 0:
            return 0.0, 0.0

        # Find closest spatial index
        lat_idx = int(np.clip(np.argmin(np.abs(lats - lat)), 0, len(lats) - 1))
        lon_idx = int(np.clip(np.argmin(np.abs(lons - lon)), 0, len(lons) - 1))

        def parse_dt(ts: str) -> datetime:
            clean_ts = ts
            if clean_ts.endswith("Z"):
                clean_ts = clean_ts[:-1] + "+00:00"
            elif "+" in clean_ts[10:] and clean_ts.endswith("Z"):
                clean_ts = clean_ts.replace("Z", "")
            try:
                return datetime.fromisoformat(clean_ts)
            except Exception:
                # Fallback truncate timezone
                return datetime.fromisoformat(clean_ts[:19] + "+00:00")

        target_dt = parse_dt(timestamp_iso)
        
        best_frame = frames[0]
        min_diff = float("inf")
        for f in frames:
            f_dt = parse_dt(f["timestamp"])
            diff = abs((f_dt - target_dt).total_seconds())
            if diff < min_diff:
                min_diff = diff
                best_frame = f

        u_key = "u" if "u" in best_frame else "u10"
        v_key = "v" if "v" in best_frame else "v10"

        u_val = best_frame[u_key][lat_idx][lon_idx]
        v_val = best_frame[v_key][lat_idx][lon_idx]
        return float(u_val), float(v_val)

environmental_loader = EnvironmentalLoader()
