import math
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
from backend.modules.module_0_data.spatial_db import spatial_db
from backend.modules.module_0_data.case_manager import case_manager

class SpatioTemporalAISFilter:
    """
    Spatio-Temporal Candidate Retrieval:
    Extracts all vessels and their complete trajectories that intersect the 
    hindcast origin space-time search envelope.
    """

    def _haversine(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
        return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def _point_to_segment_dist(self, px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
        dx = (x2 - x1)
        dy = (y2 - y1)
        if dx == 0 and dy == 0:
            return self._haversine(px, py, x1, y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        proj_lat = x1 + t * dx
        proj_lon = y1 + t * dy
        return self._haversine(px, py, proj_lat, proj_lon)

    def filter_candidate_vessels(
        self,
        case_id: str,
        origin_lat: float,
        origin_lon: float,
        search_radius_km: float,
        window_start_iso: str,
        window_end_iso: str
    ) -> Dict[str, Any]:
        """
        Queries AIS database for candidate vessels intersecting the space-time window.
        Returns candidate vessels and their complete chronological telemetry.
        """
        # 1. Query spatial database
        matching_positions = spatial_db.query_spatiotemporal_window(
            case_id=case_id,
            center_lat=origin_lat,
            center_lon=origin_lon,
            radius_km=search_radius_km,
            start_time_iso=window_start_iso,
            end_time_iso=window_end_iso
        )

        # 2. Get distinct candidate MMSIs
        candidate_mmsis = {p["mmsi"] for p in matching_positions}

        # 3. Retrieve full voyages for all candidates for deep trajectory & anomaly analysis
        all_tracks = spatial_db.get_all_vessel_tracks(case_id)
        win_start_norm = spatial_db._to_utc_z(window_start_iso)
        win_end_norm = spatial_db._to_utc_z(window_end_iso)

        # Include dark vessels (deliberate AIS blackout spanning across origin window)
        for mmsi, track in all_tracks.items():
            if mmsi in candidate_mmsis or not track:
                continue
            track.sort(key=lambda x: x["timestamp"])
            if spatial_db._to_utc_z(track[0]["timestamp"]) <= win_end_norm and spatial_db._to_utc_z(track[-1]["timestamp"]) >= win_start_norm:
                dists = [self._haversine(p["latitude"], p["longitude"], origin_lat, origin_lon) for p in track]
                if dists and min(dists) <= search_radius_km * 1.5:
                    candidate_mmsis.add(mmsi)
        
        candidates: List[Dict[str, Any]] = []
        for mmsi in candidate_mmsis:
            track = all_tracks.get(mmsi, [])
            if not track:
                continue
                
            # Filter positions within case window
            track.sort(key=lambda x: x["timestamp"])
            meta = track[0]
            
            # Positions specifically within origin window
            positions_in_window = [p for p in matching_positions if p["mmsi"] == mmsi]
            if positions_in_window:
                min_dist_km = min(p["distance_to_center_km"] for p in positions_in_window)
            else:
                min_dist_km = min((self._haversine(p["latitude"], p["longitude"], origin_lat, origin_lon) for p in track), default=999.0)

            # Interpolate distance along trajectory segments spanning or near origin window
            for i in range(len(track) - 1):
                p1, p2 = track[i], track[i + 1]
                if spatial_db._to_utc_z(p1["timestamp"]) <= win_end_norm and spatial_db._to_utc_z(p2["timestamp"]) >= win_start_norm:
                    seg_dist = self._point_to_segment_dist(origin_lat, origin_lon, p1["latitude"], p1["longitude"], p2["latitude"], p2["longitude"])
                    if seg_dist < min_dist_km:
                        min_dist_km = seg_dist

            candidates.append({
                "mmsi": mmsi,
                "imo": meta.get("imo", 0),
                "vessel_name": meta.get("vessel_name", "UNKNOWN"),
                "vessel_type": meta.get("vessel_type", "Cargo"),
                "length": meta.get("length", 150.0),
                "draft": meta.get("draft", 8.0),
                "is_suspect_seed": bool(meta.get("is_suspect_seed", False)),
                "min_distance_to_origin_km": round(min_dist_km, 3),
                "window_positions_count": len(positions_in_window),
                "total_trajectory_points": len(track),
                "trajectory": track
            })

        # Sort candidates by minimum distance to origin
        candidates.sort(key=lambda x: x["min_distance_to_origin_km"])

        return {
            "total_candidates_found": len(candidates),
            "search_origin": {"latitude": origin_lat, "longitude": origin_lon},
            "search_radius_km": search_radius_km,
            "time_window": {"start": window_start_iso, "end": window_end_iso},
            "candidates": candidates
        }

spatiotemporal_filter = SpatioTemporalAISFilter()
