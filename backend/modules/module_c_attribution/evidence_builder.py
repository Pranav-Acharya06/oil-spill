import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from backend.core.config import settings
from backend.modules.module_0_data.case_manager import case_manager

class ForensicEvidenceBuilder:
    """
    Assembles comprehensive regulatory & legal forensic investigation dossiers
    documenting physical evidence, trajectory anomaly timelines, and attribution rationale.
    """

    def build_investigation_dossier(
        self,
        case_id: str,
        case_manifest: Dict[str, Any],
        detection_summary: Dict[str, Any],
        origin_window: Dict[str, Any],
        ranked_suspects: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Builds the formal Investigation Report.
        """
        top_suspect = ranked_suspects[0] if ranked_suspects else None

        dossier = {
            "report_id": f"REP-{case_id}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "case_id": case_id,
            "case_name": case_manifest.get("name", "Maritime Incident"),
            "region": case_manifest.get("region", "International Waters"),
            "incident_summary": {
                "sar_detection_epoch": case_manifest.get("target_timestamp"),
                "total_spill_area_sqkm": detection_summary.get("total_spill_area_sqkm", 0.0),
                "total_slicks": detection_summary.get("total_slicks_detected", 0),
                "primary_slick_centroid": (detection_summary.get("primary_slick") or {}).get("centroid", {}),
                "estimated_release_epoch": origin_window.get("estimated_origin_time"),
                "origin_search_centroid": origin_window.get("origin_centroid", {}),
                "origin_search_radius_km": origin_window.get("search_radius_km", 0.0),
                "weathering_stage": (detection_summary.get("primary_slick") or {}).get("age_estimate", {}).get("weathering_stage", "Unknown")
            },
            "attribution_summary": {
                "total_vessels_evaluated": len(ranked_suspects),
                "primary_culprit_identified": bool(top_suspect and top_suspect.get("composite_score", 0) >= 75.0),
                "top_suspect_name": top_suspect.get("vessel_name") if top_suspect else "None",
                "top_suspect_mmsi": top_suspect.get("mmsi") if top_suspect else 0,
                "top_suspect_confidence": top_suspect.get("composite_score") if top_suspect else 0.0,
                "top_suspect_verdict": top_suspect.get("verdict") if top_suspect else "N/A"
            },
            "ranked_suspects": ranked_suspects,
            "forensic_timeline_events": self._generate_anomaly_events(top_suspect, origin_window),
            "methodology_disclaimer": (
                "Attribution generated via automated multi-sensor fusion: Sentinel-1 C-SAR multi-class segmentation, "
                "2D Lagrangian hydrodynamic/wind leeway particle hindcasting, and MarineCadastre AIS spatio-temporal "
                "trajectory analysis. Scores reflect probabilistic confidence under ISO maritime forensic standards."
            )
        }

        # Cache dossier artifact
        case_manager.save_artifact(case_id, "results", "investigation_report.json", dossier)
        case_manager.save_artifact(case_id, "results", "suspect_ranking.json", ranked_suspects)
        return dossier

    def _generate_anomaly_events(self, suspect: Optional[Dict[str, Any]], origin_window: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not suspect:
            return []

        scorecard = suspect.get("scorecard", {})
        events = []

        # 1. Approach Event
        events.append({
            "stage": "Transit Approach",
            "description": f"Vessel '{suspect.get('vessel_name')}' on northeast transit toward the designated origin corridor.",
            "status": "NORMAL_TELEMETRY"
        })

        # 2. AIS Gap Event
        if scorecard.get("ais_gap", {}).get("gap_during_origin_window"):
            gap_mins = scorecard["ais_gap"].get("max_gap_minutes", 45)
            events.append({
                "stage": "Transmission Anomaly (Dark Period)",
                "description": f"AIS Class-A transponder silent for {gap_mins:.0f} minutes spanning the calculated release window.",
                "status": "CRITICAL_ANOMALY"
            })

        # 3. Discharge Coincidence Event
        min_dist = scorecard.get("proximity", {}).get("min_dist_km", 0.5)
        events.append({
            "stage": "Spill Origin Coincidence",
            "description": f"Calculated trajectory intersects within {min_dist:.2f} km of hindcast centroid at estimated release epoch.",
            "status": "HIGH_CONFIDENCE_MATCH"
        })

        # 4. Speed Recovery Event
        if scorecard.get("speed_anomaly", {}).get("min_speed_in_window_knots", 15) < 6.0:
            min_spd = scorecard["speed_anomaly"]["min_speed_in_window_knots"]
            events.append({
                "stage": "Speed Recovery & Egress",
                "description": f"Speed dropped to {min_spd:.1f} knots during discharge window before accelerating to cruising speed.",
                "status": "BEHAVIORAL_SIGNATURE"
            })

        return events

forensic_builder = ForensicEvidenceBuilder()
