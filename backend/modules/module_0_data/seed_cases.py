import json
import math
import numpy as np
from PIL import Image
from pathlib import Path
from datetime import datetime, timedelta
from typing import Tuple, Dict, Any, List, Optional
from backend.core.config import settings
from backend.modules.module_0_data.case_manager import case_manager
from backend.modules.module_0_data.synthetic_ais_generator import ais_generator
from backend.modules.module_0_data.environmental_loader import environmental_loader
from backend.modules.module_0_data.spatial_db import spatial_db

def generate_synthetic_sar_scene(
    width: int = 512,
    height: int = 512,
    slick_center: tuple = (250, 240),
    slick_radius: int = 45,
    lookalike_center: tuple = (120, 380),
    num_ships: int = 6,
    has_coast: bool = True
) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
    """
    Generates synthetic Sentinel-1 C-Band SAR backscatter array (dB scale)
    and corresponding multi-class ground truth mask:
    Classes:
    0: Background / Deep Sea (moderate backscatter ~ -12 dB)
    1: Oil Spill (dark, low backscatter ~ -24 dB due to dampened capillary waves)
    2: Look-alike Slick / Low-wind (dark ~ -19 dB, diffuse edges)
    3: Ship (very bright point reflector ~ +8 dB)
    4: Land / Coastline (bright, textured ~ -3 dB)
    """
    np.random.seed(42)

    # Base sea surface with Rayleigh / K-distribution speckle noise
    sea_db = np.random.normal(loc=-12.0, scale=2.2, size=(height, width))
    mask = np.zeros((height, width), dtype=np.uint8)

    y, x = np.ogrid[:height, :width]

    # 1. Add Land Coastline
    if has_coast:
        coast_line = (x < 65 + 15 * np.sin(y / 40.0))
        sea_db[coast_line] = np.random.normal(loc=-2.5, scale=3.5, size=sea_db[coast_line].shape)
        mask[coast_line] = 4

    # 2. Add Oil Spill (Slick with realistic organic/elongated shape)
    sy, sx = slick_center
    dist_spill = ((x - sx) / 1.6) ** 2 + ((y - sy) / 0.8) ** 2
    # Add wavy perturbation to slick boundary
    perturbation = 25 * np.sin(x / 12.0) * np.cos(y / 15.0)
    spill_region = (dist_spill + perturbation < slick_radius ** 2) & (mask == 0)
    sea_db[spill_region] = np.random.normal(loc=-23.5, scale=1.4, size=sea_db[spill_region].shape)
    mask[spill_region] = 1

    # 3. Add Look-alike (Low wind / biogenic film)
    ly, lx = lookalike_center
    dist_lookalike = ((x - lx) / 1.1) ** 2 + ((y - ly) / 1.4) ** 2
    lookalike_region = (dist_lookalike < 35 ** 2) & (mask == 0)
    sea_db[lookalike_region] = np.random.normal(loc=-18.5, scale=1.6, size=sea_db[lookalike_region].shape)
    mask[lookalike_region] = 2

    # 4. Add Ship Targets (Bright point reflectors)
    ship_coords = [
        (210, 180), (320, 290), (410, 150), (160, 440), (380, 400), (280, 110)
    ]
    for py, px in ship_coords[:num_ships]:
        if 0 <= py < height and 0 <= px < width and mask[py, px] != 4:
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    if 0 <= py + dy < height and 0 <= px + dx < width:
                        sea_db[py + dy, px + dx] = np.random.uniform(5.0, 12.0)
                        mask[py + dy, px + dx] = 3

    meta = {
        "sensor": "Sentinel-1B C-SAR",
        "polarization": "VV (Interferometric Wide Swath)",
        "spatial_resolution_m": 10.0,
        "dimensions": [height, width],
        "calibration": "Sigma0 (dB)",
        "mean_sea_backscatter_db": -12.0,
        "spill_contrast_db": -11.5
    }

    return sea_db, mask, meta

def seed_all_cases():
    print("[Seed] Initializing demonstration cases...")

    cases_def = [
        {
            "case_id": "CASE-001_MUMBAI_OFFSHORE",
            "name": "Mumbai Offshore Crude Spill",
            "region": "Arabian Sea / Mumbai High",
            "description": "Seeded suspect vessel (MT Ocean Phantom) detected with AIS gap and sharp speed drop coinciding with Sentinel-1 SAR spill detection.",
            "bbox": [18.70, 72.20, 19.30, 72.85],
            "center_lat": 18.95,
            "center_lon": 72.48,
            "target_timestamp": "2026-08-15T11:30:00Z",
            "suspect_mode": "full_anomaly",
            "slick_center": (260, 250),
            "slick_radius": 50,
            "has_coast": True,
            "current_bearing": 65.0, # ENE
            "current_speed": 0.42,
            "wind_speed": 7.2,
            "wind_dir_from": 240.0,
            "spill_origin_lat": 18.988,
            "spill_origin_lon": 72.461,
            "spill_hours_ago": 2.5,
            "start_hours_before": 8.0,
            "duration_hours": 18.0
        },
        {
            "case_id": "CASE-002_SINGAPORE_STRAIT",
            "name": "Singapore Strait Traffic Corridor",
            "region": "Strait of Malacca & Singapore",
            "description": "High-density maritime traffic corridor with multiple candidate cargo and container ships under heavy current drift.",
            "bbox": [1.10, 103.60, 1.45, 104.10],
            "center_lat": 1.25,
            "center_lon": 103.85,
            "target_timestamp": "2026-08-20T08:15:00Z",
            "suspect_mode": "speed_drop_only",
            "slick_center": (230, 270),
            "slick_radius": 40,
            "has_coast": True,
            "current_bearing": 95.0, # Eastward
            "current_speed": 0.65,
            "wind_speed": 5.4,
            "wind_dir_from": 210.0,
            "spill_origin_lat": 1.23,
            "spill_origin_lon": 103.82,
            "spill_hours_ago": 2.5,
            "start_hours_before": 8.0,
            "duration_hours": 18.0
        },
        {
            "case_id": "CASE-003_PERSIAN_GULF",
            "name": "Persian Gulf Weathered Slick",
            "region": "Persian Gulf / Strait of Hormuz",
            "description": "Weathered and fragmented oil slick with extended drift hindcast and multi-vessel attribution.",
            "bbox": [26.20, 55.40, 27.00, 56.50],
            "center_lat": 26.60,
            "center_lon": 55.95,
            "target_timestamp": "2026-08-25T14:00:00Z",
            "suspect_mode": "gap_only",
            "slick_center": (280, 220),
            "slick_radius": 48,
            "has_coast": False,
            "current_bearing": 130.0,
            "current_speed": 0.38,
            "wind_speed": 8.5,
            "wind_dir_from": 310.0,
            "spill_origin_lat": 26.643,
            "spill_origin_lon": 55.681,
            "spill_hours_ago": 7.83,
            "start_hours_before": 12.0,
            "duration_hours": 20.0
        }
    ]

    for c in cases_def:
        case_id = c["case_id"]
        print(f"Creating {case_id}...")
        case_manager.create_case(
            case_id=case_id,
            name=c["name"],
            region=c["region"],
            description=c["description"],
            bbox=c["bbox"],
            target_timestamp=c["target_timestamp"]
        )

        target_dt = datetime.fromisoformat(c["target_timestamp"].replace("Z", "+00:00"))
        start_hours = c.get("start_hours_before", 8.0)
        start_dt = target_dt - timedelta(hours=start_hours)

        # 1. Generate & Save SAR
        sea_db, mask, sar_meta = generate_synthetic_sar_scene(
            slick_center=c["slick_center"],
            slick_radius=c["slick_radius"],
            has_coast=c["has_coast"]
        )
        sar_meta["acquisition_time"] = c["target_timestamp"]
        sar_meta["bbox"] = c["bbox"]
        
        # Save raw numpy array
        case_dir = case_manager.get_case_path(case_id)
        np.save(case_dir / "sar" / "sar_intensity_db.npy", sea_db)
        np.save(case_dir / "sar" / "ground_truth_mask.npy", mask)
        
        # Save visual PNG (normalized 0-255)
        norm_img = ((np.clip(sea_db, -30.0, 5.0) + 30.0) / 35.0 * 255.0).astype(np.uint8)
        Image.fromarray(norm_img).save(case_dir / "sar" / "sar_preview.png")
        case_manager.save_artifact(case_id, "sar", "metadata.json", sar_meta)

        # 2. Generate & Save Ocean Currents
        ocean_data = environmental_loader.generate_ocean_current_slice(
            bbox=c["bbox"],
            start_time=start_dt,
            duration_hours=c.get("duration_hours", 18.0),
            base_current_speed=c["current_speed"],
            base_current_bearing=c["current_bearing"]
        )
        case_manager.save_artifact(case_id, "ocean", "currents.json", ocean_data)

        # 3. Generate & Save Wind
        wind_data = environmental_loader.generate_wind_slice(
            bbox=c["bbox"],
            start_time=start_dt,
            duration_hours=c.get("duration_hours", 18.0),
            base_wind_speed=c["wind_speed"],
            base_wind_direction_from=c["wind_dir_from"]
        )
        case_manager.save_artifact(case_id, "wind", "wind.json", wind_data)

        # 4. Generate & Save AIS Traffic
        ais_records = ais_generator.generate_scenario(
            center_lat=c["center_lat"],
            center_lon=c["center_lon"],
            start_time=start_dt,
            duration_hours=c.get("duration_hours", 18.0),
            interval_minutes=10.0,
            num_normal_vessels=9,
            suspect_mode=c["suspect_mode"],
            spill_origin_lat=c.get("spill_origin_lat", c["center_lat"] - 0.02),
            spill_origin_lon=c.get("spill_origin_lon", c["center_lon"] - 0.03),
            spill_time=target_dt - timedelta(hours=c.get("spill_hours_ago", 2.5))
        )
        case_manager.save_artifact(case_id, "ais", "vessel_records.json", ais_records)
        
        # GeoJSON Tracks
        geojson_tracks = ais_generator.to_geojson_tracks(ais_records)
        case_manager.save_artifact(case_id, "ais", "vessel_tracks.json", geojson_tracks)
        
        # Insert into Spatial SQLite DB
        spatial_db.insert_records(case_id, ais_records)

        print(f"Case {case_id} successfully seeded with {len(ais_records)} AIS points.")

    # 5. Ingest Real-World Showcase Case (NOAA AIS + Open-Meteo Currents/Wind + Sentinel-1 SAR)
    try:
        from backend.modules.module_0_data.real_data_ingestor import real_data_ingestor
        real_data_ingestor.ingest_case()
    except Exception as e:
        print(f"[Seed] Real data ingest notice: {e}")

if __name__ == "__main__":
    seed_all_cases()
