import os
import json
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from backend.core.config import settings

SUBDIRS = ["sar", "ocean", "wind", "ais", "hindcast", "results"]

class CaseManager:
    """
    Manages structured file artifacts and metadata for investigation cases.
    Directory structure:
    CASE-XXX/
    ├── sar/         (image.npy / metadata.json)
    ├── ocean/       (currents.json)
    ├── wind/        (wind.json)
    ├── ais/         (vessel_tracks.csv / vessel_tracks.json)
    ├── hindcast/    (origin_window.json / particles.json)
    └── results/     (suspect_ranking.json / investigation_report.json)
    """

    def __init__(self, root_dir: Optional[Path] = None):
        self.root_dir = Path(root_dir) if root_dir else settings.CASES_ROOT
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def get_case_path(self, case_id: str) -> Path:
        return self.root_dir / case_id

    def list_cases(self) -> List[Dict[str, Any]]:
        cases = []
        if not self.root_dir.exists():
            return cases
        
        for p in self.root_dir.iterdir():
            if p.is_dir():
                manifest_path = p / "manifest.json"
                if manifest_path.exists():
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            manifest = json.load(f)
                            cases.append(manifest)
                    except Exception:
                        cases.append({"case_id": p.name, "name": p.name, "created_at": "Unknown"})
                else:
                    cases.append({
                        "case_id": p.name,
                        "name": p.name.replace("_", " ").title(),
                        "created_at": datetime.fromtimestamp(p.stat().st_ctime).isoformat()
                    })
        return sorted(cases, key=lambda x: x.get("created_at", ""), reverse=True)

    def create_case(
        self,
        case_id: str,
        name: str,
        region: str,
        description: str = "",
        bbox: Optional[List[float]] = None,
        target_timestamp: Optional[str] = None
    ) -> Dict[str, Any]:
        case_path = self.get_case_path(case_id)
        case_path.mkdir(parents=True, exist_ok=True)
        
        for sub in SUBDIRS:
            (case_path / sub).mkdir(parents=True, exist_ok=True)
            
        manifest = {
            "case_id": case_id,
            "name": name,
            "region": region,
            "description": description,
            "bbox": bbox or [18.5, 72.0, 19.5, 73.0], # [min_lat, min_lon, max_lat, max_lon]
            "target_timestamp": target_timestamp or datetime.now(timezone.utc).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "status": "INITIALIZED",
            "artifacts": {sub: [] for sub in SUBDIRS}
        }
        
        manifest_path = case_path / "manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
            
        return manifest

    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        case_path = self.get_case_path(case_id)
        manifest_path = case_path / "manifest.json"
        if not manifest_path.exists():
            return None
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
            
        # Dynamically refresh artifact listing
        for sub in SUBDIRS:
            sub_dir = case_path / sub
            if sub_dir.exists():
                manifest["artifacts"][sub] = [f.name for f in sub_dir.iterdir() if f.is_file()]
        return manifest

    def save_artifact(
        self,
        case_id: str,
        category: str,
        filename: str,
        data: Any,
        is_json: bool = True
    ) -> Path:
        if category not in SUBDIRS:
            raise ValueError(f"Invalid category {category}. Must be one of {SUBDIRS}")
        
        case_path = self.get_case_path(case_id)
        target_dir = case_path / category
        target_dir.mkdir(parents=True, exist_ok=True)
        
        target_file = target_dir / filename
        if is_json:
            with open(target_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        else:
            if isinstance(data, (bytes, bytearray)):
                with open(target_file, "wb") as f:
                    f.write(data)
            else:
                with open(target_file, "w", encoding="utf-8") as f:
                    f.write(str(data))
                    
        # Update manifest timestamp
        manifest_path = case_path / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
            manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
            if filename not in manifest.get("artifacts", {}).get(category, []):
                manifest.setdefault("artifacts", {}).setdefault(category, []).append(filename)
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2)
                
        return target_file

    def load_artifact(self, case_id: str, category: str, filename: str) -> Optional[Any]:
        target_file = self.get_case_path(case_id) / category / filename
        if not target_file.exists():
            return None
        if target_file.suffix in [".json", ".geojson"]:
            with open(target_file, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            with open(target_file, "r", encoding="utf-8") as f:
                return f.read()

case_manager = CaseManager()
