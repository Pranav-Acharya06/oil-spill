import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from pathlib import Path

class DataCompatibilityValidator:
    """
    Performs comprehensive pre-flight verification across multi-modal SAR, AIS, 
    Ocean Current, and Wind datasets before running detection, drift hindcast, and attribution.
    """

    def validate_case(self, case_manifest: Dict[str, Any], case_dir: Path) -> Dict[str, Any]:
        report = {
            "case_id": case_manifest.get("case_id", "UNKNOWN"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "overall_status": "READY", # READY, WARNING, FAILED
            "readiness_score": 100,
            "checks": [],
            "issues": [],
            "recommendations": []
        }

        bbox = case_manifest.get("bbox", [0, 0, 0, 0]) # [min_lat, min_lon, max_lat, max_lon]
        target_timestamp_str = case_manifest.get("target_timestamp")
        target_dt = None
        if target_timestamp_str:
            ts = target_timestamp_str[:-1] + "+00:00" if target_timestamp_str.endswith("Z") else target_timestamp_str
            target_dt = datetime.fromisoformat(ts)

        # 1. Validate SAR Imagery
        sar_check = self._validate_sar(case_dir, bbox, target_dt)
        report["checks"].append(sar_check)

        # 2. Validate Ocean Currents (HYCOM)
        ocean_check = self._validate_ocean(case_dir, bbox, target_dt)
        report["checks"].append(ocean_check)

        # 3. Validate Wind (ERA5/GFS)
        wind_check = self._validate_wind(case_dir, bbox, target_dt)
        report["checks"].append(wind_check)

        # 4. Validate AIS Traffic
        ais_check = self._validate_ais(case_dir, bbox, target_dt)
        report["checks"].append(ais_check)

        # Compute overall status & score
        all_checks = [sar_check, ocean_check, wind_check, ais_check]
        errors = [c for c in all_checks if c["status"] == "FAIL"]
        warnings = [c for c in all_checks if c["status"] == "WARNING"]

        if errors:
            report["overall_status"] = "INCOMPATIBLE"
            report["readiness_score"] = max(0, 100 - len(errors) * 35 - len(warnings) * 15)
        elif warnings:
            report["overall_status"] = "READY_WITH_WARNINGS"
            report["readiness_score"] = max(40, 100 - len(warnings) * 15)
        else:
            report["overall_status"] = "READY"
            report["readiness_score"] = 100

        for c in all_checks:
            report["issues"].extend(c.get("issues", []))
            report["recommendations"].extend(c.get("recommendations", []))

        return report

    def _validate_sar(self, case_dir: Path, bbox: List[float], target_dt: Optional[datetime]) -> Dict[str, Any]:
        sar_dir = case_dir / "sar"
        metadata_file = sar_dir / "metadata.json"
        
        result = {
            "name": "SAR Imagery Validation",
            "check_name": "sar",
            "status": "PASSED",
            "message": "SAR imagery is available and readable.",
            "details": {},
            "issues": [],
            "recommendations": []
        }

        if not sar_dir.exists() or not any(sar_dir.iterdir()):
            result["status"] = "FAIL"
            result["issues"].append("SAR scene file or metadata is missing from case repository.")
            result["recommendations"].append("Import a Sentinel-1 SAR scene or initialize a default scenario.")
            return result

        if metadata_file.exists():
            try:
                with open(metadata_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                    result["details"] = {
                        "satellite": meta.get("sensor", "Sentinel-1 C-SAR"),
                        "polarization": meta.get("polarization", "VV / VH"),
                        "acquisition_time": meta.get("acquisition_time"),
                        "resolution_meters": meta.get("spatial_resolution_m", 10.0),
                        "dimensions": meta.get("dimensions", [512, 512])
                    }
                    if target_dt and "acquisition_time" in meta:
                        sar_dt = datetime.fromisoformat(meta["acquisition_time"].replace("Z", "+00:00"))
                        time_diff_hours = abs((sar_dt - target_dt).total_seconds()) / 3600.0
                        if time_diff_hours > 3.0:
                            result["status"] = "WARNING"
                            result["issues"].append(f"SAR acquisition differs from target investigation epoch by {time_diff_hours:.1f} hours.")
            except Exception as e:
                result["status"] = "WARNING"
                result["issues"].append(f"Failed to read SAR metadata: {str(e)}")
        else:
            result["status"] = "WARNING"
            result["issues"].append("SAR metadata.json missing; relying on default SAR georeferencing.")

        return result

    def _validate_ocean(self, case_dir: Path, bbox: List[float], target_dt: Optional[datetime]) -> Dict[str, Any]:
        ocean_file = case_dir / "ocean" / "currents.json"
        result = {
            "name": "Ocean Hydrodynamics (HYCOM) Validation",
            "check_name": "ocean",
            "status": "PASSED",
            "message": "Ocean current data is available and readable.",
            "details": {},
            "issues": [],
            "recommendations": []
        }

        if not ocean_file.exists():
            result["status"] = "FAIL"
            result["issues"].append("Ocean currents slice (currents.json) not found in case directory.")
            result["recommendations"].append("Generate or cache ocean hydrodynamic vectors for the bounding box.")
            return result

        try:
            with open(ocean_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                spatial = data.get("spatial_domain", {})
                temporal = data.get("temporal_domain", {})
                
                result["details"] = {
                    "source": data.get("source", "HYCOM"),
                    "spatial_bounds": [spatial.get("min_lat"), spatial.get("min_lon"), spatial.get("max_lat"), spatial.get("max_lon")],
                    "time_coverage": f"{temporal.get('start_time')} to {temporal.get('end_time')}",
                    "frames_count": temporal.get("num_frames", len(data.get("frames", [])))
                }

                # Verify spatial coverage
                if len(bbox) == 4:
                    if (spatial.get("min_lat", 90) > bbox[0] or spatial.get("max_lat", -90) < bbox[2] or
                        spatial.get("min_lon", 180) > bbox[1] or spatial.get("max_lon", -180) < bbox[3]):
                        result["status"] = "FAIL"
                        result["issues"].append("Ocean current grid does not fully encompass the investigation bounding box.")
        except Exception as e:
            result["status"] = "FAIL"
            result["issues"].append(f"Corrupted ocean currents data: {str(e)}")

        return result

    def _validate_wind(self, case_dir: Path, bbox: List[float], target_dt: Optional[datetime]) -> Dict[str, Any]:
        wind_file = case_dir / "wind" / "wind.json"
        result = {
            "name": "Atmospheric 10m Wind (ERA5) Validation",
            "check_name": "wind",
            "status": "PASSED",
            "message": "Wind data is available and readable.",
            "details": {},
            "issues": [],
            "recommendations": []
        }

        if not wind_file.exists():
            result["status"] = "FAIL"
            result["issues"].append("Wind vector dataset (wind.json) not found in case directory.")
            result["recommendations"].append("Generate or cache ERA5/GFS surface wind vectors for this case.")
            return result

        try:
            with open(wind_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                spatial = data.get("spatial_domain", {})
                temporal = data.get("temporal_domain", {})
                
                result["details"] = {
                    "source": data.get("source", "ERA5"),
                    "spatial_bounds": [spatial.get("min_lat"), spatial.get("min_lon"), spatial.get("max_lat"), spatial.get("max_lon")],
                    "time_coverage": f"{temporal.get('start_time')} to {temporal.get('end_time')}",
                    "frames_count": temporal.get("num_frames", len(data.get("frames", [])))
                }
        except Exception as e:
            result["status"] = "FAIL"
            result["issues"].append(f"Corrupted wind data: {str(e)}")

        return result

    def _validate_ais(self, case_dir: Path, bbox: List[float], target_dt: Optional[datetime]) -> Dict[str, Any]:
        ais_file = case_dir / "ais" / "vessel_tracks.json"
        result = {
            "name": "AIS Vessel Traffic Validation",
            "check_name": "ais",
            "status": "PASSED",
            "message": "AIS vessel tracks are available and readable.",
            "details": {},
            "issues": [],
            "recommendations": []
        }

        if not ais_file.exists():
            result["status"] = "FAIL"
            result["issues"].append("AIS track data (vessel_tracks.json) not found in case directory.")
            result["recommendations"].append("Generate synthetic AIS traffic or import MarineCadastre AIS CSV.")
            return result

        try:
            with open(ais_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                features = data.get("features", [])
                vessel_count = len(features)
                suspects = [f for f in features if f.get("properties", {}).get("is_suspect_seed", False)]
                
                result["details"] = {
                    "total_vessels_tracked": vessel_count,
                    "seeded_suspect_present": len(suspects) > 0,
                    "vessel_names": [f.get("properties", {}).get("vessel_name") for f in features[:5]]
                }

                if vessel_count == 0:
                    result["status"] = "WARNING"
                    result["issues"].append("Zero vessels found in the selected AIS temporal window.")
        except Exception as e:
            result["status"] = "FAIL"
            result["issues"].append(f"Corrupted AIS dataset: {str(e)}")

        return result

data_validator = DataCompatibilityValidator()
