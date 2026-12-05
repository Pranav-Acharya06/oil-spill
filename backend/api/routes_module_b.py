from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, Any, Optional
from pydantic import BaseModel
from backend.modules.module_0_data.case_manager import case_manager
from backend.modules.module_b_drift.hindcast import drift_hindcaster
from backend.modules.module_b_drift.forecast import drift_forecaster

router = APIRouter(prefix="/drift", tags=["Module B - Drift Hindcast & Forecast"])

class HindcastRequest(BaseModel):
    hindcast_hours: Optional[float] = 5.0
    time_step_minutes: Optional[float] = 10.0
    num_particles: Optional[int] = 80
    custom_centroid_lat: Optional[float] = None
    custom_centroid_lon: Optional[float] = None
    custom_area_sqkm: Optional[float] = None

class ForecastRequest(BaseModel):
    forecast_hours: Optional[float] = 18.0
    time_step_minutes: Optional[float] = 20.0
    num_particles: Optional[int] = 60

@router.post("/{case_id}/hindcast", summary="Run Backward Lagrangian Hindcast to determine Origin Space-Time Window")
def run_hindcast(case_id: str, req: Optional[HindcastRequest] = None) -> Dict[str, Any]:
    req = req or HindcastRequest()
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")

    # Load environmental data
    ocean_data = case_manager.load_artifact(case_id, "ocean", "currents.json")
    wind_data = case_manager.load_artifact(case_id, "wind", "wind.json")
    if not ocean_data or not wind_data:
        raise HTTPException(status_code=400, detail="Missing ocean or wind environmental data")

    # Determine spill starting centroid
    sar_meta = case_manager.load_artifact(case_id, "sar", "metadata.json") or {}
    start_time_iso = sar_meta.get("acquisition_time", case.get("target_timestamp"))

    detection_summary = case_manager.load_artifact(case_id, "results", "detection_summary.json")
    
    c_lat = req.custom_centroid_lat
    c_lon = req.custom_centroid_lon
    area_sqkm = req.custom_area_sqkm
    est_age_hours = None

    if c_lat is None or c_lon is None:
        if detection_summary and detection_summary.get("primary_slick"):
            primary = detection_summary["primary_slick"]
            c_lat = primary["centroid"]["latitude"]
            c_lon = primary["centroid"]["longitude"]
            area_sqkm = primary["area_sqkm"]
            if "age_estimate" in primary:
                est_age_hours = primary["age_estimate"].get("rough_age_hours_mean")
        else:
            # Fallback to case bbox center
            bbox = case.get("bbox", [18.5, 72.0, 19.5, 73.0])
            c_lat = (bbox[0] + bbox[2]) / 2.0
            c_lon = (bbox[1] + bbox[3]) / 2.0
            area_sqkm = 1.2

    spill_centroid = {"latitude": float(c_lat), "longitude": float(c_lon)}

    results = drift_hindcaster.run_hindcast(
        start_time_iso=start_time_iso,
        spill_centroid=spill_centroid,
        spill_area_sqkm=float(area_sqkm or 1.0),
        ocean_data=ocean_data,
        wind_data=wind_data,
        hindcast_hours=req.hindcast_hours or 5.0,
        time_step_minutes=req.time_step_minutes or 10.0,
        num_particles=req.num_particles or 80,
        estimated_age_hours=est_age_hours
    )

    # Save artifacts in case repository
    case_manager.save_artifact(case_id, "hindcast", "origin_window.json", results["origin_window"])
    case_manager.save_artifact(case_id, "hindcast", "hindcast_trajectories.json", results)

    return results

@router.post("/{case_id}/forecast", summary="Run Forward Lagrangian Forecast to predict slick spread & trajectory")
def run_forecast(case_id: str, req: Optional[ForecastRequest] = None) -> Dict[str, Any]:
    req = req or ForecastRequest()
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")

    ocean_data = case_manager.load_artifact(case_id, "ocean", "currents.json")
    wind_data = case_manager.load_artifact(case_id, "wind", "wind.json")
    if not ocean_data or not wind_data:
        raise HTTPException(status_code=400, detail="Missing ocean or wind environmental data")

    sar_meta = case_manager.load_artifact(case_id, "sar", "metadata.json") or {}
    start_time_iso = sar_meta.get("acquisition_time", case.get("target_timestamp"))

    detection_summary = case_manager.load_artifact(case_id, "results", "detection_summary.json")
    if detection_summary and detection_summary.get("primary_slick"):
        primary = detection_summary["primary_slick"]
        c_lat = primary["centroid"]["latitude"]
        c_lon = primary["centroid"]["longitude"]
        area_sqkm = primary["area_sqkm"]
    else:
        bbox = case.get("bbox", [18.5, 72.0, 19.5, 73.0])
        c_lat = (bbox[0] + bbox[2]) / 2.0
        c_lon = (bbox[1] + bbox[3]) / 2.0
        area_sqkm = 1.2

    spill_centroid = {"latitude": float(c_lat), "longitude": float(c_lon)}

    results = drift_forecaster.run_forecast(
        start_time_iso=start_time_iso,
        spill_centroid=spill_centroid,
        spill_area_sqkm=float(area_sqkm),
        ocean_data=ocean_data,
        wind_data=wind_data,
        forecast_hours=req.forecast_hours or 18.0,
        time_step_minutes=req.time_step_minutes or 20.0,
        num_particles=req.num_particles or 60
    )

    case_manager.save_artifact(case_id, "hindcast", "forecast_trajectories.json", results)
    return results

@router.get("/{case_id}/origin-window", summary="Get the computed origin space-time window")
def get_origin_window(case_id: str) -> Dict[str, Any]:
    window = case_manager.load_artifact(case_id, "hindcast", "origin_window.json")
    if not window:
        raise HTTPException(status_code=404, detail="Origin window not found. Run hindcast first.")
    return window

@router.get("/{case_id}/hindcast-trajectories", summary="Get backward particle trajectories")
def get_hindcast_trajectories(case_id: str) -> Dict[str, Any]:
    traj = case_manager.load_artifact(case_id, "hindcast", "hindcast_trajectories.json")
    if not traj:
        raise HTTPException(status_code=404, detail="Hindcast trajectories not found. Run hindcast first.")
    return traj

@router.get("/{case_id}/forecast-trajectories", summary="Get forward particle trajectories")
def get_forecast_trajectories(case_id: str) -> Dict[str, Any]:
    traj = case_manager.load_artifact(case_id, "hindcast", "forecast_trajectories.json")
    if not traj:
        raise HTTPException(status_code=404, detail="Forecast trajectories not found. Run forecast first.")
    return traj
