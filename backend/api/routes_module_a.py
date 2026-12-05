import io
import cv2
import numpy as np
from PIL import Image
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query, Body, Response
from fastapi.responses import FileResponse, StreamingResponse
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from backend.modules.module_0_data.case_manager import case_manager
from backend.modules.module_a_detection.preprocessor import sar_preprocessor
from backend.modules.module_a_detection.model_registry import model_registry
from backend.modules.module_a_detection.characterizer import spill_characterizer

router = APIRouter(prefix="/detection", tags=["Module A - Spill Detection & Characterization"])

class RunDetectionRequest(BaseModel):
    model_id: Optional[str] = "unet_sar_v1"
    filter_type: Optional[str] = "lee"
    filter_window: Optional[int] = 5
    confidence_threshold: Optional[float] = 0.50

class SetActiveModelRequest(BaseModel):
    model_id: str

@router.get("/models", summary="List all available segmentation models in registry")
def list_models() -> List[Dict[str, Any]]:
    return model_registry.list_models()

@router.post("/models/active", summary="Set the active segmentation model")
def set_active_model(req: SetActiveModelRequest) -> Dict[str, Any]:
    try:
        model_registry.set_active_model(req.model_id)
        return {"status": "SUCCESS", "active_model_id": req.model_id}
    except KeyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{case_id}/run", summary="Run SAR Preprocessing, Multi-Class Segmentation & Characterization")
def run_detection(case_id: str, req: Optional[RunDetectionRequest] = None) -> Dict[str, Any]:
    req = req or RunDetectionRequest()
    case = case_manager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")

    case_path = case_manager.get_case_path(case_id)
    sar_npy_path = case_path / "sar" / "sar_intensity_db.npy"
    if not sar_npy_path.exists():
        raise HTTPException(status_code=400, detail="SAR intensity array missing for this case")

    # 1. Load Raw SAR Intensity (dB)
    sar_db = np.load(sar_npy_path)
    
    # 2. Preprocess (Lee Speckle Filter & Normalization)
    filtered_db, norm_img = sar_preprocessor.preprocess(
        sar_db,
        filter_type=req.filter_type or "lee",
        window_size=req.filter_window or 5
    )

    # 3. Model Inference
    try:
        model = model_registry.get_model(req.model_id)
    except KeyError as e:
        raise HTTPException(status_code=400, detail=str(e))
    pred_mask, prob_map = model.predict(norm_img, confidence_threshold=req.confidence_threshold)

    # 4. Spill Characterization & Age Estimation
    bbox = case.get("bbox", [18.5, 72.0, 19.5, 73.0])
    char_results = spill_characterizer.characterize_spill(
        predicted_mask=pred_mask,
        bbox=bbox,
        pixel_res_m=10.0
    )

    # 5. Generate & Save Colorized Segmentation Mask PNG
    # Colors: 0=Sea (Dark Blue), 1=Oil Spill (Red/Black), 2=Lookalike (Purple), 3=Ship (Yellow), 4=Land (Tan)
    color_map = {
        0: [15, 32, 67],     # Sea Surface
        1: [235, 45, 45],    # Oil Spill (Vibrant Red)
        2: [142, 68, 173],   # Look-alike (Purple)
        3: [241, 196, 15],   # Ship (Bright Yellow)
        4: [211, 168, 107]   # Land (Tan)
    }
    h, w = pred_mask.shape
    color_img = np.zeros((h, w, 3), dtype=np.uint8)
    for class_id, rgb in color_map.items():
        color_img[pred_mask == class_id] = rgb

    # Save artifacts
    mask_png_path = case_path / "sar" / "segmented_mask.png"
    Image.fromarray(color_img).save(mask_png_path)
    
    # Save predicted mask npy
    np.save(case_path / "sar" / "predicted_mask.npy", pred_mask)

    # Save GeoJSON
    case_manager.save_artifact(case_id, "sar", "spill_polygons.geojson", char_results["geojson"])
    
    summary = {
        "case_id": case_id,
        "model_used": model.get_model_info(),
        "filter_applied": req.filter_type,
        "total_slicks_detected": char_results["total_slicks_detected"],
        "total_spill_area_sqkm": char_results["total_spill_area_sqkm"],
        "primary_slick": char_results["primary_slick"],
        "pixel_dimensions": [h, w],
        "mask_artifact": "segmented_mask.png",
        "geojson_artifact": "spill_polygons.geojson"
    }
    case_manager.save_artifact(case_id, "results", "detection_summary.json", summary)

    return {
        "status": "SUCCESS",
        "summary": summary,
        "polygons": char_results["geojson"]
    }

@router.get("/{case_id}/mask-image", summary="Get colorized multi-class segmentation mask PNG")
def get_mask_image(case_id: str):
    mask_file = case_manager.get_case_path(case_id) / "sar" / "segmented_mask.png"
    if not mask_file.exists():
        raise HTTPException(status_code=404, detail="Segmented mask image not found. Run detection first.")
    return FileResponse(mask_file, media_type="image/png")

@router.get("/{case_id}/polygons", summary="Get extracted oil spill polygons as GeoJSON")
def get_spill_polygons(case_id: str) -> Dict[str, Any]:
    geo = case_manager.load_artifact(case_id, "sar", "spill_polygons.geojson")
    if not geo:
        raise HTTPException(status_code=404, detail="Spill polygons not found. Run detection first.")
    return geo

@router.get("/{case_id}/summary", summary="Get persisted spill detection summary")
def get_detection_summary(case_id: str) -> Dict[str, Any]:
    summary = case_manager.load_artifact(case_id, "results", "detection_summary.json")
    if not summary:
        raise HTTPException(status_code=404, detail="Detection summary not found. Run detection first.")
    return summary
