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
            min_dist_km = min((p["distance_to_center_km"] for p in positions_in_window), default=999.0)

            candidates.append({
                "mmsi": mmsi,
                "imo": meta.get("imo", 0),
                "vessel_name": meta.get("vessel_name", "UNKNOWN"),
                "vessel_type": meta.get("vessel_type", "Cargo"),
                "length": meta.get("length", 150.0),
                "draft": meta.get("draft", 8.0),
                "is_suspect_seed": bool(meta.get("is_suspect_seed", False)),
                "min_distance_to_origin_km": min_dist_km,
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
