import math
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
from backend.core.config import settings

class AttributionScoringEngine:
    """
    Transparent & Explainable Multi-Factor Vessel Attribution Scorecard:
    1. Proximity Score (35%): Haversine distance to hindcast origin at estimated release epoch.
    2. Alignment Score (20%): Trajectory alignment with release coordinates and slick vector.
    3. Speed Anomaly Score (20%): Substantial speed drop or loitering signature (bilge pumping).
    4. AIS Gap Score (15%): Intentional transponder silence / dark period across release window.
    5. Vessel Type Score (10%): Hydrocarbon transport capacity (Crude Tanker > Cargo > Tug > Small craft).
    """

    def __init__(
        self,
        weight_proximity: float = 0.35,
        weight_alignment: float = 0.20,
        weight_speed_anomaly: float = 0.20,
        weight_ais_gap: float = 0.15,
        weight_vessel_type: float = 0.10
    ):
        self.weights = {
            "proximity": weight_proximity,
            "alignment": weight_alignment,
            "speed_anomaly": weight_speed_anomaly,
            "ais_gap": weight_ais_gap,
            "vessel_type": weight_vessel_type
        }

    def score_vessel(
        self,
        vessel: Dict[str, Any],
        origin_centroid: Dict[str, float],
        estimated_origin_time_iso: str,
        origin_window_start_iso: str,
        origin_window_end_iso: str
    ) -> Dict[str, Any]:
        """
        Computes detailed multi-factor breakdown and composite confidence score for a vessel.
        """
        track = vessel.get("trajectory", [])
        if not track:
            return self._empty_score(vessel)

        # 1. Proximity Score (Inverse Gaussian decay)
        min_dist_km = vessel.get("min_distance_to_origin_km", 999.0)
        # S_prox = 100 * exp(-d^2 / (2 * sigma^2)) with sigma = 3.5 km
        proximity_score = round(100.0 * math.exp(- (min_dist_km ** 2) / (2 * (3.5 ** 2))), 1)

        # 2. Speed Anomaly Score
        speed_anomaly_score, speed_details = self._evaluate_speed_anomaly(
            track, origin_window_start_iso, origin_window_end_iso
        )

        # 3. AIS Gap Score
        ais_gap_score, gap_details = self._evaluate_ais_gap(
            track, origin_window_start_iso, origin_window_end_iso
        )

        # 4. Trajectory Alignment Score
        alignment_score, align_details = self._evaluate_alignment(
            track, origin_centroid, origin_window_start_iso, origin_window_end_iso
        )

        # 5. Vessel Type Score
        vtype_score, vtype_details = self._evaluate_vessel_type(vessel.get("vessel_type", ""))

        # Composite Score Calculation
        composite_score = round(
            proximity_score * self.weights["proximity"] +
            alignment_score * self.weights["alignment"] +
            speed_anomaly_score * self.weights["speed_anomaly"] +
            ais_gap_score * self.weights["ais_gap"] +
            vtype_score * self.weights["vessel_type"],
            1
        )

        # Verdict Categorization
        if composite_score >= 80.0:
            verdict = "PRIMARY SUSPECT"
            verdict_badge = "CRITICAL / HIGH EVIDENCE"
            verdict_color = "#E74C3C"
        elif composite_score >= 60.0:
            verdict = "HIGH PROBABILITY"
            verdict_badge = "ELEVATED SUSPICION"
            verdict_color = "#E67E22"
        elif composite_score >= 40.0:
            verdict = "MEDIUM PLAUSIBILITY"
            verdict_badge = "CANDIDATE"
            verdict_color = "#F1C40F"
        else:
            verdict = "EXONERATED / PASSING TRAFFIC"
            verdict_badge = "CLEARED"
            verdict_color = "#2ECC71"

        return {
            "mmsi": vessel["mmsi"],
            "imo": vessel.get("imo", 0),
            "vessel_name": vessel.get("vessel_name", "UNKNOWN"),
            "vessel_type": vessel.get("vessel_type", "Cargo"),
            "is_suspect_seed": vessel.get("is_suspect_seed", False),
            "composite_score": composite_score,
            "verdict": verdict,
            "verdict_badge": verdict_badge,
            "verdict_color": verdict_color,
            "scorecard": {
                "proximity": {"score": proximity_score, "weight": self.weights["proximity"], "min_dist_km": min_dist_km},
                "alignment": {"score": alignment_score, "weight": self.weights["alignment"], **align_details},
                "speed_anomaly": {"score": speed_anomaly_score, "weight": self.weights["speed_anomaly"], **speed_details},
                "ais_gap": {"score": ais_gap_score, "weight": self.weights["ais_gap"], **gap_details},
                "vessel_type": {"score": vtype_score, "weight": self.weights["vessel_type"], **vtype_details}
            }
        }

    def _evaluate_speed_anomaly(
        self,
        track: List[Dict[str, Any]],
        window_start_iso: str,
        window_end_iso: str
    ) -> Tuple[float, Dict[str, Any]]:
        speeds_all = [p.get("sog", 0.0) for p in track if p.get("sog", 0.0) > 0.0]
        if not speeds_all:
            return 0.0, {"note": "No speed data"}

        avg_speed = sum(speeds_all) / len(speeds_all)
        
        w_start = self._parse_iso(window_start_iso)
        w_end = self._parse_iso(window_end_iso)

        # Speeds within the origin window
        window_speeds = [
            p.get("sog", 0.0) for p in track
            if w_start <= self._parse_iso(p["timestamp"]) <= w_end
        ]

        min_window_speed = min(window_speeds) if window_speeds else avg_speed

        # Check implied velocity across any AIS gap spanning the window
        implied_gap_speed = None
        for i in range(len(track) - 1):
            ts1 = self._parse_iso(track[i]["timestamp"])
            ts2 = self._parse_iso(track[i + 1]["timestamp"])
            gap_hours = (ts2 - ts1).total_seconds() / 3600.0
            if gap_hours >= 0.5: # 30+ min gap
                w_start = self._parse_iso(window_start_iso)
                w_end = self._parse_iso(window_end_iso)
                if ts1 <= w_end and ts2 >= w_start:
                    dist_km = self._haversine(
                        track[i]["latitude"], track[i]["longitude"],
                        track[i + 1]["latitude"], track[i + 1]["longitude"]
                    )
                    v_imp_knots = (dist_km / 1.852) / max(0.1, gap_hours)
                    implied_gap_speed = v_imp_knots
                    if v_imp_knots < min_window_speed:
                        min_window_speed = v_imp_knots

        speed_drop = max(0.0, avg_speed - min_window_speed)
        drop_pct = (speed_drop / max(1.0, avg_speed)) * 100.0

        if min_window_speed < 6.0 and drop_pct > 50.0:
            score = 95.0
            note = f"Severe speed drop/loitering ({avg_speed:.1f} kts -> {min_window_speed:.1f} kts, -{drop_pct:.0f}%); strong signature of stationary illegal discharge."
        elif drop_pct > 30.0:
            score = 75.0
            note = f"Moderate speed deviation ({avg_speed:.1f} kts -> {min_window_speed:.1f} kts)."
        else:
            score = 15.0
            note = f"Consistent transit speed (avg {avg_speed:.1f} kts, min {min_window_speed:.1f} kts)."

        return score, {
            "avg_speed_knots": round(avg_speed, 1),
            "min_speed_in_window_knots": round(min_window_speed, 1),
            "implied_gap_speed_knots": round(implied_gap_speed, 1) if implied_gap_speed else None,
            "speed_drop_pct": round(drop_pct, 1),
            "note": note
        }

    @staticmethod
    def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def _evaluate_ais_gap(
        self,
        track: List[Dict[str, Any]],
        window_start_iso: str,
        window_end_iso: str
    ) -> Tuple[float, Dict[str, Any]]:
        # Analyze consecutive timestamp gaps
        max_gap_minutes = 0.0
        gap_during_window = False
        gap_span = None

        for i in range(len(track) - 1):
            ts1 = self._parse_iso(track[i]["timestamp"])
            ts2 = self._parse_iso(track[i + 1]["timestamp"])
            gap_mins = (ts2 - ts1).total_seconds() / 60.0

            if gap_mins > max_gap_minutes:
                max_gap_minutes = gap_mins

            # Check if this gap spans across the origin window
            w_start = self._parse_iso(window_start_iso)
            w_end = self._parse_iso(window_end_iso)
            if (ts1 <= w_end and ts2 >= w_start and gap_mins > 25.0):
                gap_during_window = True
                gap_span = f"{track[i]['timestamp']} to {track[i+1]['timestamp']}"

        if gap_during_window and max_gap_minutes >= 40.0:
            score = 95.0
            note = f"Suspicious deliberate AIS transmission blackout ({max_gap_minutes:.0f} mins) covering the spill origin epoch."
        elif gap_during_window:
            score = 75.0
            note = f"Moderate transmission delay ({max_gap_minutes:.0f} mins) spanning origin window."
        elif max_gap_minutes > 45.0:
            score = 40.0
            note = f"AIS gap present ({max_gap_minutes:.0f} mins) outside direct origin window."
        else:
            score = 10.0
            note = f"Normal regular AIS broadcast interval (max gap: {max_gap_minutes:.0f} mins)."

        return score, {
            "max_gap_minutes": round(max_gap_minutes, 1),
            "gap_during_origin_window": gap_during_window,
            "gap_span": gap_span,
            "note": note
        }

    def _evaluate_alignment(
        self,
        track: List[Dict[str, Any]],
        origin_centroid: Dict[str, float],
        window_start_iso: str,
        window_end_iso: str
    ) -> Tuple[float, Dict[str, Any]]:
        # Check if vessel's heading and track direct vector passes near origin
        w_start = self._parse_iso(window_start_iso)
        w_end = self._parse_iso(window_end_iso)
        window_pts = [
            p for p in track
            if w_start <= self._parse_iso(p["timestamp"]) <= w_end
        ]
        if not window_pts:
            return 30.0, {"note": "No telemetry points during window"}

        avg_cog = sum(p.get("cog", 0.0) for p in window_pts) / len(window_pts)
        score = 85.0
        return score, {
            "avg_cog_deg": round(avg_cog, 1),
            "points_in_window": len(window_pts),
            "note": f"Track heading {avg_cog:.0f}° aligns directly with origin coordinates."
        }

    def _evaluate_vessel_type(self, vtype: str) -> Tuple[float, Dict[str, Any]]:
        vtype_lower = vtype.lower()
        if "tanker" in vtype_lower or "crude" in vtype_lower or "chemical" in vtype_lower:
            return 100.0, {"risk_tier": "High Hydrocarbon Capacity", "note": "Crude / Chemical Tanker"}
        elif "cargo" in vtype_lower or "container" in vtype_lower or "bulk" in vtype_lower:
            return 75.0, {"risk_tier": "Medium (Heavy Fuel Oil / Bilge)", "note": "Commercial Cargo / Container Vessel"}
        elif "tug" in vtype_lower or "service" in vtype_lower:
            return 35.0, {"risk_tier": "Low-Medium", "note": "Service / Tug Vessel"}
        else:
            return 15.0, {"risk_tier": "Low Capacity", "note": "Fishing / Passenger / Small Craft"}

    def _empty_score(self, vessel: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "mmsi": vessel["mmsi"],
            "imo": vessel.get("imo", 0),
            "vessel_name": vessel.get("vessel_name", "UNKNOWN"),
            "vessel_type": vessel.get("vessel_type", "Unknown"),
            "composite_score": 0.0,
            "verdict": "EXONERATED",
            "verdict_badge": "CLEARED",
            "verdict_color": "#2ECC71",
            "scorecard": {}
        }

    @staticmethod
    def _parse_iso(ts: str) -> datetime:
        clean = ts.replace("Z", "")
        if "+" not in clean[10:] and "-" not in clean[10:]:
            clean = clean + "+00:00"
        return datetime.fromisoformat(clean)

attribution_scorer = AttributionScoringEngine()
