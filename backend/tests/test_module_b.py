import unittest
from starlette.testclient import TestClient
from backend.main import app
from backend.modules.module_0_data.environmental_loader import EnvironmentalLoader
from backend.modules.module_b_drift.lagrangian_engine import LagrangianDriftEngine
from backend.modules.module_b_drift.hindcast import DriftHindcaster
from backend.modules.module_b_drift.forecast import DriftForecaster

class TestModuleB(unittest.TestCase):

    def setUp(self):
        self.engine = LagrangianDriftEngine(windage_factor=0.03, diffusion_coeff=10.0)
        self.hindcaster = DriftHindcaster()
        self.forecaster = DriftForecaster()
        self.env_loader = EnvironmentalLoader()
        self.client = TestClient(app)

    def test_lagrangian_engine_physics(self):
        bbox = [18.0, 72.0, 19.0, 73.0]
        start_time = "2026-08-15T06:00:00Z"
        from datetime import datetime
        st_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        
        ocean = self.env_loader.generate_ocean_current_slice(bbox, st_dt, duration_hours=4.0)
        wind = self.env_loader.generate_wind_slice(bbox, st_dt, duration_hours=4.0)

        # Velocity check
        u_tot, v_tot = self.engine.calculate_particle_velocity(18.5, 72.5, start_time, ocean, wind)
        self.assertIsInstance(u_tot, float)
        self.assertIsInstance(v_tot, float)

        # Step particle forward and backward
        fwd_lat, fwd_lon = self.engine.step_particle(18.5, 72.5, start_time, 600.0, ocean, wind)
        bwd_lat, bwd_lon = self.engine.step_particle(18.5, 72.5, start_time, -600.0, ocean, wind)
        
        self.assertNotEqual((fwd_lat, fwd_lon), (18.5, 72.5))
        self.assertNotEqual((bwd_lat, bwd_lon), (18.5, 72.5))

    def test_hindcast_origin_window_reconstruction(self):
        bbox = [18.0, 72.0, 19.0, 73.0]
        start_time = "2026-08-15T10:00:00Z"
        from datetime import datetime
        st_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        
        ocean = self.env_loader.generate_ocean_current_slice(bbox, st_dt, duration_hours=6.0)
        wind = self.env_loader.generate_wind_slice(bbox, st_dt, duration_hours=6.0)

        results = self.hindcaster.run_hindcast(
            start_time_iso=start_time,
            spill_centroid={"latitude": 18.95, "longitude": 72.48},
            spill_area_sqkm=1.5,
            ocean_data=ocean,
            wind_data=wind,
            hindcast_hours=3.0,
            time_step_minutes=10.0,
            num_particles=40,
            estimated_age_hours=2.0
        )

        self.assertEqual(results["status"], "SUCCESS")
        self.assertIn("origin_window", results)
        window = results["origin_window"]
        self.assertIn("origin_centroid", window)
        self.assertIn("search_radius_km", window)
        self.assertGreater(window["search_radius_km"], 0.0)
        self.assertIn("origin_time_window_start", window)
        self.assertIn("origin_time_window_end", window)
        self.assertEqual(results["trajectory_geojson"]["type"], "FeatureCollection")

    def test_forecast_trajectory(self):
        bbox = [18.0, 72.0, 19.0, 73.0]
        start_time = "2026-08-15T10:00:00Z"
        from datetime import datetime
        st_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        
        ocean = self.env_loader.generate_ocean_current_slice(bbox, st_dt, duration_hours=6.0)
        wind = self.env_loader.generate_wind_slice(bbox, st_dt, duration_hours=6.0)

        results = self.forecaster.run_forecast(
            start_time_iso=start_time,
            spill_centroid={"latitude": 18.95, "longitude": 72.48},
            spill_area_sqkm=1.5,
            ocean_data=ocean,
            wind_data=wind,
            forecast_hours=6.0,
            time_step_minutes=20.0,
            num_particles=30
        )

        self.assertEqual(results["status"], "SUCCESS")
        self.assertIn("timeline", results)
        self.assertGreater(len(results["timeline"]), 0)
        self.assertEqual(results["trajectory_geojson"]["type"], "FeatureCollection")

    def test_api_drift_endpoints(self):
        # Run detection first to seed detection summary
        self.client.post("/api/v1/detection/CASE-001_MUMBAI_OFFSHORE/run")

        # 1. Hindcast API
        resp_hind = self.client.post("/api/v1/drift/CASE-001_MUMBAI_OFFSHORE/hindcast", json={
            "hindcast_hours": 4.0,
            "time_step_minutes": 10.0,
            "num_particles": 50
        })
        self.assertEqual(resp_hind.status_code, 200)
        data = resp_hind.json()
        self.assertIn("origin_window", data)

        # Origin window endpoint
        resp_win = self.client.get("/api/v1/drift/CASE-001_MUMBAI_OFFSHORE/origin-window")
        self.assertEqual(resp_win.status_code, 200)
        self.assertIn("origin_centroid", resp_win.json())

        # 2. Forecast API
        resp_fore = self.client.post("/api/v1/drift/CASE-001_MUMBAI_OFFSHORE/forecast", json={
            "forecast_hours": 12.0,
            "time_step_minutes": 30.0,
            "num_particles": 40
        })
        self.assertEqual(resp_fore.status_code, 200)
        self.assertIn("timeline", resp_fore.json())

if __name__ == "__main__":
    unittest.main()
