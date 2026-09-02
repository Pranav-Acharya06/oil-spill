from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from backend.modules.module_0_data.case_manager import case_manager
from backend.modules.module_c_attribution.spatiotemporal_filter import spatiotemporal_filter
from backend.modules.module_c_attribution.scoring_engine import attribution_scorer
from backend.modules.module_c_attribution.evidence_builder import forensic_builder

router = APIRouter(prefix="/attribution", tags=["Module C - AIS Vessel Attribution"])

class AttributionRequest(BaseModel):
    custom_search_radius_km: Optional[float] = None
    weight_proximity: Optional[float] = 0.35
    weight_alignment: Optional[float] = 0.20
    weight_speed_anomaly: Optional[float] = 0.20
    weight_ais_gap: Optional[float] = 0.15
    weight_vessel_type: Optional[float] = 0.10

@router.post("/{case_id}/run", summary="Run Spatio-Temporal Candidate Retrieval & Multi-Factor Attribution Scoring")
def run_attribution(case_id: str, req: Optional[AttributionRequest] = None) -> Dict[str, Any]:
    req = req or AttributionRequest()
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")

    # 1. Load Origin Window from Module B (or compute fallback from case)
    origin_window = case_manager.load_artifact(case_id, "hindcast", "origin_window.json")
    if not origin_window:
        raise HTTPException(status_code=400, detail="Hindcast origin window not found. Run drift hindcast first.")

    detection_summary = case_manager.load_artifact(case_id, "results", "detection_summary.json") or {}

    origin_lat = origin_window["origin_centroid"]["latitude"]
    origin_lon = origin_window["origin_centroid"]["longitude"]
    search_radius = req.custom_search_radius_km or origin_window.get("search_radius_km", 15.0)
    w_start = origin_window["origin_time_window_start"]
    w_end = origin_window["origin_time_window_end"]
    est_origin_time = origin_window["estimated_origin_time"]

    # 2. Filter Candidate Vessels
    filter_result = spatiotemporal_filter.filter_candidate_vessels(
        case_id=case_id,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        search_radius_km=search_radius,
        window_start_iso=w_start,
        window_end_iso=w_end
    )

    candidates = filter_result.get("candidates", [])

    # If weights provided, configure scorer
    if req.weight_proximity is not None:
        attribution_scorer.weights["proximity"] = req.weight_proximity
        attribution_scorer.weights["alignment"] = req.weight_alignment or 0.20
        attribution_scorer.weights["speed_anomaly"] = req.weight_speed_anomaly or 0.20
        attribution_scorer.weights["ais_gap"] = req.weight_ais_gap or 0.15
        attribution_scorer.weights["vessel_type"] = req.weight_vessel_type or 0.10

    # 3. Score Each Candidate Vessel
    ranked_suspects = []
    for vessel in candidates:
        scored = attribution_scorer.score_vessel(
            vessel=vessel,
            origin_centroid={"latitude": origin_lat, "longitude": origin_lon},
            estimated_origin_time_iso=est_origin_time,
            origin_window_start_iso=w_start,
            origin_window_end_iso=w_end
        )
        ranked_suspects.append(scored)

    # Sort by composite score descending
    ranked_suspects.sort(key=lambda x: x["composite_score"], reverse=True)
    
    # Assign ranks
    for idx, s in enumerate(ranked_suspects):
        s["rank"] = idx + 1

    # 4. Build Formal Investigation Dossier
    dossier = forensic_builder.build_investigation_dossier(
        case_id=case_id,
        case_manifest=case,
        detection_summary=detection_summary,
        origin_window=origin_window,
        ranked_suspects=ranked_suspects
    )

    return {
        "status": "SUCCESS",
        "total_suspects_evaluated": len(ranked_suspects),
        "primary_suspect": ranked_suspects[0] if ranked_suspects else None,
        "ranked_suspects": ranked_suspects,
        "report_summary": dossier["attribution_summary"]
    }

@router.get("/{case_id}/suspects", summary="Get ranked suspect vessels")
def get_suspects(case_id: str) -> List[Dict[str, Any]]:
    suspects = case_manager.load_artifact(case_id, "results", "suspect_ranking.json")
    if suspects is None:
        raise HTTPException(status_code=404, detail="Suspect ranking not found. Run attribution first.")
    return suspects

@router.get("/{case_id}/report", summary="Get complete forensic investigation report")
def get_investigation_report(case_id: str) -> Dict[str, Any]:
    report = case_manager.load_artifact(case_id, "results", "investigation_report.json")
    if not report:
        raise HTTPException(status_code=404, detail="Investigation report not found. Run attribution first.")
    return report
