import unittest
import shutil
import tempfile
import math
from pathlib import Path
from datetime import datetime, timedelta
from backend.core.config import settings
from backend.modules.module_0_data.case_manager import CaseManager
from backend.modules.module_0_data.synthetic_ais_generator import SyntheticAISGenerator
from backend.modules.module_0_data.environmental_loader import EnvironmentalLoader
from backend.modules.module_0_data.validator import DataCompatibilityValidator
from backend.modules.module_0_data.spatial_db import SpatialAISDatabase
from backend.modules.module_0_data.real_data_ingestor import RealDataIngestor

class TestModule0(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_case_manager_lifecycle(self):
        mgr = CaseManager(root_dir=self.temp_dir)
        case_id = "TEST-CASE-001"
        
        manifest = mgr.create_case(
            case_id=case_id,
            name="Test Incident",
            region="Arabian Sea",
            description="Testing case manager lifecycle",
            bbox=[18.0, 72.0, 19.0, 73.0]
        )
        self.assertEqual(manifest["case_id"], case_id)
        self.assertEqual(manifest["status"], "INITIALIZED")
        
        case_path = mgr.get_case_path(case_id)
        self.assertTrue((case_path / "sar").exists())
        self.assertTrue((case_path / "ocean").exists())
        self.assertTrue((case_path / "wind").exists())
        self.assertTrue((case_path / "ais").exists())
        self.assertTrue((case_path / "hindcast").exists())
        self.assertTrue((case_path / "results").exists())

        sample_data = {"sensor": "Sentinel-1", "resolution_m": 10.0}
        saved_path = mgr.save_artifact(case_id, "sar", "metadata.json", sample_data)
        self.assertTrue(saved_path.exists())
        
        loaded = mgr.load_artifact(case_id, "sar", "metadata.json")
        self.assertEqual(loaded["sensor"], "Sentinel-1")
        
        all_cases = mgr.list_cases()
        self.assertEqual(len(all_cases), 1)
        self.assertEqual(all_cases[0]["case_id"], case_id)

    def test_synthetic_ais_seeded_suspect(self):
        gen = SyntheticAISGenerator(seed=42)
        start_time = datetime(2026, 8, 15, 6, 0, 0)
        spill_time = datetime(2026, 8, 15, 9, 30, 0)
        
        records = gen.generate_scenario(
            center_lat=18.95,
            center_lon=72.48,
            start_time=start_time,
            duration_hours=8.0,
            num_normal_vessels=5,
            suspect_mode="full_anomaly",
            spill_origin_lat=18.95,
            spill_origin_lon=72.48,
            spill_time=spill_time
        )
        
        self.assertGreater(len(records), 0)
        suspect_records = [r for r in records if r["is_suspect_seed"]]
        self.assertGreater(len(suspect_records), 0)
        self.assertEqual(suspect_records[0]["mmsi"], 538009871)
        self.assertEqual(suspect_records[0]["vessel_name"], "MT Ocean Phantom")
        
        speeds = [r["sog"] for r in suspect_records]
        self.assertLess(min(speeds), 5.0)
        self.assertGreater(max(speeds), 13.0)
        
        geojson = gen.to_geojson_tracks(records)
        self.assertEqual(geojson["type"], "FeatureCollection")
        self.assertEqual(len(geojson["features"]), 6)

    def test_environmental_loader_interpolation(self):
        loader = EnvironmentalLoader()
        bbox = [18.0, 72.0, 19.0, 73.0]
        start_time = datetime(2026, 8, 15, 6, 0, 0)
        
        ocean = loader.generate_ocean_current_slice(bbox, start_time, duration_hours=6.0)
        self.assertEqual(ocean["dataset_type"], "ocean_currents")
        self.assertEqual(len(ocean["frames"]), 7)
        
        u, v = loader.interpolate_vectors(ocean, lat=18.5, lon=72.5, timestamp_iso="2026-08-15T08:00:00Z")
        self.assertIsInstance(u, float)
        self.assertIsInstance(v, float)
        self.assertGreater(math.hypot(u, v), 0.0)

    def test_data_compatibility_validator(self):
        mgr = CaseManager(root_dir=self.temp_dir)
        case_id = "VALIDATION-CASE"
        manifest = mgr.create_case(case_id, "Val Case", "Arabian Sea", bbox=[18.7, 72.2, 19.3, 72.8], target_timestamp="2026-08-15T11:30:00Z")
        
        val = DataCompatibilityValidator()
        empty_report = val.validate_case(manifest, mgr.get_case_path(case_id))
        self.assertEqual(empty_report["overall_status"], "INCOMPATIBLE")
        self.assertGreater(len(empty_report["issues"]), 0)

    def test_spatial_database(self):
        db_file = self.temp_dir / "test_spatial.db"
        db = SpatialAISDatabase(db_path=db_file)
        
        records = [
            {
                "mmsi": 123456789,
                "imo": 9876543,
                "vessel_name": "Test Tanker",
                "vessel_type": "Tanker",
                "vessel_type_code": 80,
                "length": 250.0,
                "width": 44.0,
                "draft": 14.0,
                "timestamp": "2026-08-15T10:00:00Z",
                "latitude": 18.95,
                "longitude": 72.48,
                "sog": 12.5,
                "cog": 45.0,
                "heading": 45,
                "nav_status": "Under way",
                "is_suspect_seed": True
            },
            {
                "mmsi": 999999999,
                "imo": 1111111,
                "vessel_name": "Distant Cargo",
                "vessel_type": "Cargo",
                "vessel_type_code": 70,
                "length": 180.0,
                "width": 28.0,
                "draft": 9.0,
                "timestamp": "2026-08-15T10:00:00Z",
                "latitude": 21.00,
                "longitude": 75.00,
                "sog": 14.0,
                "cog": 90.0,
                "heading": 90,
                "nav_status": "Under way",
                "is_suspect_seed": False
            }
        ]
        
        db.insert_records("CASE-001", records)
        
        results = db.query_spatiotemporal_window(
            case_id="CASE-001",
            center_lat=18.95,
            center_lon=72.48,
            radius_km=20.0,
            start_time_iso="2026-08-15T09:00:00Z",
            end_time_iso="2026-08-15T11:00:00Z"
        )
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["mmsi"], 123456789)
        self.assertLess(results[0]["distance_to_center_km"], 1.0)
        
        ddl = db.get_postgis_ddl()
        self.assertIn("CREATE EXTENSION IF NOT EXISTS postgis;", ddl)
        self.assertIn("GIST(geom)", ddl)

    def test_real_ingestor_normalizes_marinecadastre_csv(self):
        csv_path = self.temp_dir / "ais.csv"
        csv_path.write_text(
            "MMSI,BaseDateTime,LAT,LON,SOG,COG,VesselName,VesselType\n"
            "367000001,2024-04-18 12:00:00,28.55,-89.50,11.2,135.0,Test Tanker,80\n",
            encoding="utf-8",
        )

        records = RealDataIngestor().load_external_ais_records(csv_path)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["mmsi"], 367000001)
        self.assertEqual(records[0]["timestamp"], "2024-04-18T12:00:00Z")
        self.assertEqual(records[0]["data_source"], "NOAA MarineCadastre (imported file)")

if __name__ == "__main__":
    unittest.main()
