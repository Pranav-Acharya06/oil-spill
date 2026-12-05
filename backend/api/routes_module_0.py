import os
import json
import math
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import FileResponse, HTMLResponse
from typing import Dict, Any, List, Optional
from backend.modules.module_0_data.case_manager import case_manager
from backend.modules.module_0_data.validator import data_validator
from backend.modules.module_0_data.spatial_db import spatial_db
from backend.modules.module_0_data.synthetic_ais_generator import ais_generator
from backend.modules.module_0_data.environmental_loader import environmental_loader
from backend.modules.module_0_data.map_generator import python_map_generator

router = APIRouter(prefix="/cases", tags=["Module 0 - Data Management & Preparation"])

@router.get("", summary="List all investigation cases")
def list_cases() -> List[Dict[str, Any]]:
    return case_manager.list_cases()

@router.get("/{case_id}", summary="Get case details and manifest")
def get_case(case_id: str) -> Dict[str, Any]:
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")
    return case

@router.post("/{case_id}/validate", summary="Run Data Compatibility Validator (§2.6)")
def validate_case(case_id: str) -> Dict[str, Any]:
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")
    case_path = case_manager.get_case_path(case_id)
    report = data_validator.validate_case(case, case_path)
    # Cache validation report in results artifact folder
    case_manager.save_artifact(case_id, "results", "compatibility_report.json", report)
    return report

@router.get("/{case_id}/ais/tracks", summary="Get AIS vessel trajectories as GeoJSON")
def get_ais_tracks(case_id: str) -> Dict[str, Any]:
    tracks = case_manager.load_artifact(case_id, "ais", "vessel_tracks.json")
    if not tracks:
        raise HTTPException(status_code=404, detail="AIS track data not found for this case")
    return tracks

@router.get("/{case_id}/ais/positions", summary="Query AIS positions with optional spatio-temporal filters")
def query_ais_positions(
    case_id: str,
    lat: Optional[float] = Query(None, description="Center latitude"),
    lon: Optional[float] = Query(None, description="Center longitude"),
    radius_km: Optional[float] = Query(25.0, description="Spatial search radius in km"),
    start_time: Optional[str] = Query(None, description="Start timestamp ISO"),
    end_time: Optional[str] = Query(None, description="End timestamp ISO")
) -> List[Dict[str, Any]]:
    if lat is not None and lon is not None and start_time and end_time:
        return spatial_db.query_spatiotemporal_window(
            case_id=case_id,
            center_lat=lat,
            center_lon=lon,
            radius_km=radius_km,
            start_time_iso=start_time,
            end_time_iso=end_time
        )
    records = case_manager.load_artifact(case_id, "ais", "vessel_records.json")
    if not records:
        raise HTTPException(status_code=404, detail="AIS records not found")
    return records

@router.get("/{case_id}/ais/records", summary="Get raw AIS records")
def get_ais_records(case_id: str, limit: int = Query(100, ge=1, le=10000)) -> List[Dict[str, Any]]:
    records = case_manager.load_artifact(case_id, "ais", "vessel_records.json")
    if not records:
        raise HTTPException(status_code=404, detail="AIS records not found")
    return records[:limit]

def _compute_vector_summary(data: Dict[str, Any], u_key: str, v_key: str) -> Dict[str, float]:
    frames = data.get("frames", [])
    if not frames:
        return {"mean_speed_ms": 0.0, "dominant_direction_deg": 0.0}
    u_vals = [val for row in frames[0].get(u_key, []) for val in row]
    v_vals = [val for row in frames[0].get(v_key, []) for val in row]
    if not u_vals or not v_vals:
        return {"mean_speed_ms": 0.0, "dominant_direction_deg": 0.0}
    mean_u = sum(u_vals) / len(u_vals)
    mean_v = sum(v_vals) / len(v_vals)
    speed = round(math.hypot(mean_u, mean_v), 3)
    bearing = round((math.degrees(math.atan2(mean_u, mean_v)) + 360.0) % 360.0, 1)
    return {"mean_speed_ms": speed, "dominant_direction_deg": bearing}

@router.get("/{case_id}/environmental/currents", summary="Get ocean currents matrix")
def get_ocean_currents(case_id: str) -> Dict[str, Any]:
    data = case_manager.load_artifact(case_id, "ocean", "currents.json")
    if not data:
        raise HTTPException(status_code=404, detail="Ocean hydrodynamics not found")
    data.setdefault("grid", {
        "lats": data.get("spatial_domain", {}).get("lats", []),
        "lons": data.get("spatial_domain", {}).get("lons", []),
    })
    summary = _compute_vector_summary(data, "u", "v")
    data.setdefault("mean_speed_ms", summary["mean_speed_ms"])
    data.setdefault("dominant_direction_deg", summary["dominant_direction_deg"])
    return data

@router.get("/{case_id}/environmental/wind", summary="Get surface wind vectors")
def get_wind_vectors(case_id: str) -> Dict[str, Any]:
    data = case_manager.load_artifact(case_id, "wind", "wind.json")
    if not data:
        raise HTTPException(status_code=404, detail="Wind data not found")
    summary = _compute_vector_summary(data, "u10", "v10")
    data.setdefault("mean_speed_ms", summary["mean_speed_ms"])
    data.setdefault("dominant_direction_deg", summary["dominant_direction_deg"])
    return data

@router.get("/{case_id}/sar/metadata", summary="Get SAR scene metadata")
def get_sar_metadata(case_id: str) -> Dict[str, Any]:
    meta = case_manager.load_artifact(case_id, "sar", "metadata.json")
    if not meta:
        raise HTTPException(status_code=404, detail="SAR metadata not found")
    return meta

@router.get("/{case_id}/sar/preview", summary="Get SAR scene grayscale preview image")
def get_sar_preview(case_id: str):
    preview_file = case_manager.get_case_path(case_id) / "sar" / "sar_preview.png"
    if not preview_file.exists():
        raise HTTPException(status_code=404, detail="SAR preview image not found")
    return FileResponse(preview_file, media_type="image/png")

@router.get("/system/postgis-schema", summary="Get enterprise PostgreSQL/PostGIS DDL and index scripts")
def get_postgis_schema():
    return {"sql": spatial_db.get_postgis_ddl()}

@router.get("/{case_id}/map/html", summary="Get interactive Folium map rendered directly in Python", response_class=HTMLResponse)
def get_case_map_html(
    case_id: str,
    show_spill: bool = Query(True),
    show_origin: bool = Query(True),
    show_particles: bool = Query(True),
    show_ais: bool = Query(True),
    selected_mmsi: Optional[int] = Query(None)
):
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")
    
    html = python_map_generator.generate_folium_map(
        case_id=case_id,
        show_spill=show_spill,
        show_origin=show_origin,
        show_particles=show_particles,
        show_ais=show_ais,
        selected_mmsi=selected_mmsi
    )
    return HTMLResponse(content=html, status_code=200)
