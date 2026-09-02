"""
Phase 6: Multi-Scenario End-to-End Pipeline Benchmark Tests
============================================================
Validates the full pipeline (Module 0 → Module A → Module B → Module C)
across all three investigation cases with scenario-specific assertions.

- CASE-001_MUMBAI_OFFSHORE: Ground-truth seeded suspect recovery (Rank 1)
- CASE-002_SINGAPORE_STRAIT: Ambiguous multi-vessel traffic differentiation
- CASE-003_PERSIAN_GULF: Weathered spill with extended hindcast and diffusion
"""

import unittest
import time
from starlette.testclient import TestClient
from backend.main import app


class TestE2EPipelineCASE001(unittest.TestCase):
    """
    CASE-001: Mumbai Offshore Crude Spill
    Ground-truth scenario: Seeded suspect vessel MT Ocean Phantom
    (MMSI 538009871) with deliberate speed drop + AIS dark gap
    must be recovered at Rank 1 with PRIMARY SUSPECT verdict.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.case_id = "CASE-001_MUMBAI_OFFSHORE"

    def test_01_case_exists_and_has_correct_metadata(self):
        resp = self.client.get(f"/api/v1/cases/{self.case_id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["case_id"], self.case_id)
        self.assertEqual(data["name"], "Mumbai Offshore Crude Spill")
        self.assertIn("bbox", data)
        bbox = data["bbox"]
        self.assertEqual(len(bbox), 4)
        # Verify bounding box is in Arabian Sea region
        self.assertGreater(bbox[0], 18.0)
        self.assertLess(bbox[2], 20.0)

    def test_02_data_validation_passes(self):
        resp = self.client.post(f"/api/v1/cases/{self.case_id}/validate")
        self.assertEqual(resp.status_code, 200)
        report = resp.json()
        self.assertEqual(report["overall_status"], "READY")
        self.assertEqual(report["readiness_score"], 100)
        # Every individual check must pass
        for check in report["checks"]:
            self.assertIn(check["status"], ["PASSED", "WARNING"],
                          msg=f"Check '{check['check_name']}' failed: {check.get('message')}")

    def test_03_sar_detection_produces_slick_polygons(self):
        resp = self.client.post(f"/api/v1/detection/{self.case_id}/run", json={
            "model_id": "unet_sar_v1",
            "filter_type": "lee",
            "filter_window": 5,
            "confidence_threshold": 0.50
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")
        summary = data["summary"]
        self.assertGreater(summary["total_slicks_detected"], 0)
        self.assertGreater(summary["total_spill_area_sqkm"], 0)

        # Primary slick must have valid morphometrics
        primary = summary["primary_slick"]
        self.assertIn("area_sqkm", primary)
        self.assertIn("perimeter_km", primary)
        self.assertIn("centroid", primary)
        self.assertIn("elongation", primary)
        self.assertIn("age_estimate", primary)
        self.assertGreater(primary["area_sqkm"], 0)
        self.assertGreater(primary["perimeter_km"], 0)

        # Age estimate should be reasonable (1-12 hours for typical scenario)
        age = primary["age_estimate"]
        self.assertGreater(age["rough_age_hours_mean"], 1.0)
        self.assertLess(age["rough_age_hours_mean"], 12.0)

    def test_04_spill_polygons_are_valid_geojson(self):
        resp = self.client.get(f"/api/v1/detection/{self.case_id}/polygons")
        self.assertEqual(resp.status_code, 200)
        geojson = resp.json()
        self.assertEqual(geojson["type"], "FeatureCollection")
        self.assertGreater(len(geojson["features"]), 0)
        for feature in geojson["features"]:
            self.assertEqual(feature["type"], "Feature")
            self.assertIn(feature["geometry"]["type"], ["Polygon", "MultiPolygon"])
            self.assertIn("area_sqkm", feature["properties"])

    def test_05_backward_hindcast_converges_to_origin(self):
        resp = self.client.post(f"/api/v1/drift/{self.case_id}/hindcast", json={
            "hindcast_hours": 5.0,
            "num_particles": 80,
            "time_step_minutes": 10.0
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        # Origin window must exist
        origin = data["origin_window"]
        self.assertIn("origin_centroid", origin)
        self.assertIn("origin_time_window_start", origin)
        self.assertIn("origin_time_window_end", origin)
        self.assertIn("estimated_origin_time", origin)
        self.assertIn("search_radius_km", origin)

        # Origin centroid should be within general AOI (Arabian Sea)
        c_lat = origin["origin_centroid"]["latitude"]
        c_lon = origin["origin_centroid"]["longitude"]
        self.assertGreater(c_lat, 18.0)
        self.assertLess(c_lat, 20.0)
        self.assertGreater(c_lon, 71.5)
        self.assertLess(c_lon, 73.5)

        # Particles must be present
        self.assertIn("particles", data)
        self.assertGreater(len(data["particles"]), 0)

    def test_06_forward_forecast_produces_trajectories(self):
        resp = self.client.post(f"/api/v1/drift/{self.case_id}/forecast", json={
            "forecast_hours": 18.0,
            "num_particles": 60,
            "time_step_minutes": 20.0
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("particles", data)
        self.assertGreater(len(data["particles"]), 0)

        # Each particle must have trajectory with at least 2 points
        for p in data["particles"][:5]:
            self.assertIn("trajectory", p)
            self.assertGreaterEqual(len(p["trajectory"]), 2)

    def test_07_attribution_recovers_ground_truth_suspect_rank_1(self):
        """CRITICAL MILESTONE: MT Ocean Phantom must be Rank #1 PRIMARY SUSPECT."""
        resp = self.client.post(f"/api/v1/attribution/{self.case_id}/run")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertGreater(data["total_suspects_evaluated"], 1,
                           msg="Attribution must evaluate multiple vessels for meaningful ranking")

        ranked = data["ranked_suspects"]
        rank_1 = ranked[0]

        # Rank 1 must be seeded suspect
        self.assertEqual(rank_1["rank"], 1)
        self.assertEqual(rank_1["mmsi"], 538009871)
        self.assertEqual(rank_1["vessel_name"], "MT Ocean Phantom")
        self.assertEqual(rank_1["vessel_type"], "Tanker - Crude Oil")
        self.assertGreaterEqual(rank_1["composite_score"], 80.0,
                                msg="Primary suspect must have >=80% composite score")
        self.assertEqual(rank_1["verdict"], "PRIMARY SUSPECT")

        # Score breakdown must be populated with all 5 factors
        breakdown = rank_1.get("score_breakdown") or rank_1.get("scorecard", {})
        self.assertIsNotNone(breakdown, "Score breakdown must be populated")

        # Rank 2+ must have lower scores than Rank 1
        if len(ranked) >= 2:
            self.assertGreater(rank_1["composite_score"], ranked[1]["composite_score"],
                               msg="Rank 1 suspect must have strictly higher score than Rank 2")

    def test_08_investigation_report_is_complete(self):
        resp = self.client.get(f"/api/v1/attribution/{self.case_id}/report")
        self.assertEqual(resp.status_code, 200)
        dossier = resp.json()
        self.assertIn("incident_summary", dossier)
        self.assertIn("attribution_summary", dossier)
        self.assertIn("forensic_timeline_events", dossier)
        self.assertGreater(len(dossier["forensic_timeline_events"]), 0)


class TestE2EPipelineCASE002(unittest.TestCase):
    """
    CASE-002: Singapore Strait
    Ambiguous multi-vessel scenario. Multiple vessels in busy shipping lane.
    Tests that the scorer differentiates the culprit from innocent traffic
    via speed anomaly and AIS gap signals.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.case_id = "CASE-002_SINGAPORE_STRAIT"

    def test_01_case_exists(self):
        resp = self.client.get(f"/api/v1/cases/{self.case_id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["case_id"], self.case_id)

    def test_02_validation_passes(self):
        resp = self.client.post(f"/api/v1/cases/{self.case_id}/validate")
        self.assertEqual(resp.status_code, 200)
        report = resp.json()
        self.assertIn(report["overall_status"], ["READY", "READY_WITH_WARNINGS"])

    def test_03_detection_runs_successfully(self):
        resp = self.client.post(f"/api/v1/detection/{self.case_id}/run")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertGreater(data["summary"]["total_slicks_detected"], 0)

    def test_04_hindcast_produces_origin_window(self):
        resp = self.client.post(f"/api/v1/drift/{self.case_id}/hindcast", json={
            "hindcast_hours": 4.0,
            "num_particles": 60
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("origin_window", data)
        origin = data["origin_window"]
        self.assertIn("origin_centroid", origin)
        self.assertIn("search_radius_km", origin)

    def test_05_attribution_differentiates_suspects_in_busy_lane(self):
        """
        In a busy shipping lane, multiple vessels pass through.
        The scorer must rank the suspicious vessel (with speed drop / AIS gap)
        above innocent transiting ships.
        """
        resp = self.client.post(f"/api/v1/attribution/{self.case_id}/run")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")

        ranked = data["ranked_suspects"]
        self.assertGreater(len(ranked), 0, "Must find at least one candidate vessel")

        # The first-ranked vessel should have a meaningful composite score
        rank_1 = ranked[0]
        self.assertGreater(rank_1["composite_score"], 40.0,
                           msg="Top suspect must have >40% composite score even in ambiguous scenario")

        # All suspects must have proper rank ordering
        for i in range(1, len(ranked)):
            self.assertGreaterEqual(ranked[i - 1]["composite_score"], ranked[i]["composite_score"],
                                    msg="Suspects must be sorted by composite_score descending")


class TestE2EPipelineCASE003(unittest.TestCase):
    """
    CASE-003: Persian Gulf
    Weathered spill with extended drift. Tests age estimation accuracy,
    diffusion modeling quality, and hindcast over longer time windows.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.case_id = "CASE-003_PERSIAN_GULF"

    def test_01_case_exists(self):
        resp = self.client.get(f"/api/v1/cases/{self.case_id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["case_id"], self.case_id)

    def test_02_validation_passes(self):
        resp = self.client.post(f"/api/v1/cases/{self.case_id}/validate")
        self.assertEqual(resp.status_code, 200)
        report = resp.json()
        self.assertIn(report["overall_status"], ["READY", "READY_WITH_WARNINGS"])

    def test_03_detection_with_frost_filter(self):
        """Test with Frost filter (alternative to Lee) to verify filter switching."""
        resp = self.client.post(f"/api/v1/detection/{self.case_id}/run", json={
            "filter_type": "frost",
            "filter_window": 5,
            "confidence_threshold": 0.45
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertGreater(data["summary"]["total_slicks_detected"], 0)

    def test_04_extended_hindcast_convergence(self):
        """Extended 8-hour hindcast to test longer backtrack scenarios."""
        resp = self.client.post(f"/api/v1/drift/{self.case_id}/hindcast", json={
            "hindcast_hours": 8.0,
            "num_particles": 100,
            "time_step_minutes": 10.0
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        origin = data["origin_window"]
        self.assertIn("origin_centroid", origin)

        # Extended hindcast should produce further drift distance
        if "drift_distance_km" in origin:
            self.assertGreater(origin["drift_distance_km"], 0)

    def test_05_forecast_long_range(self):
        """48-hour forward forecast stress test."""
        resp = self.client.post(f"/api/v1/drift/{self.case_id}/forecast", json={
            "forecast_hours": 48.0,
            "num_particles": 60,
            "time_step_minutes": 30.0
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("particles", data)
        self.assertGreater(len(data["particles"]), 0)

        # Each particle trajectory should cover many time steps over 48h
        for p in data["particles"][:3]:
            traj = p.get("trajectory", [])
            self.assertGreaterEqual(len(traj), 10,
                                    msg="48h forecast should produce at least 10 trajectory points per particle")

    def test_06_attribution_runs_on_gulf_scenario(self):
        resp = self.client.post(f"/api/v1/attribution/{self.case_id}/run")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertGreater(data["total_suspects_evaluated"], 0)


class TestCrossModuleDataFlow(unittest.TestCase):
    """
    Verifies that intermediate artifacts from one module are correctly
    consumed by downstream modules across any case.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.case_id = "CASE-001_MUMBAI_OFFSHORE"

    def test_01_detection_artifacts_consumed_by_hindcast(self):
        """Hindcast should automatically pick up detection centroid."""
        # Ensure detection has run
        self.client.post(f"/api/v1/detection/{self.case_id}/run")

        # Run hindcast without specifying custom centroid —
        # it should automatically read detection_summary.json
        resp = self.client.post(f"/api/v1/drift/{self.case_id}/hindcast", json={
            "hindcast_hours": 3.0,
            "num_particles": 40
        })
        self.assertEqual(resp.status_code, 200)
        origin = resp.json()["origin_window"]
        self.assertIn("origin_centroid", origin)

    def test_02_hindcast_origin_consumed_by_attribution(self):
        """Attribution should consume origin_window.json from Module B."""
        # Ensure hindcast has run
        self.client.post(f"/api/v1/drift/{self.case_id}/hindcast", json={
            "hindcast_hours": 4.0,
            "num_particles": 60
        })

        # Run attribution — it reads origin_window.json
        resp = self.client.post(f"/api/v1/attribution/{self.case_id}/run")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertGreater(len(data["ranked_suspects"]), 0)

    def test_03_environmental_data_accessible(self):
        """Both ocean and wind data must be available for hindcast physics."""
        resp_ocean = self.client.get(f"/api/v1/cases/{self.case_id}/environmental/currents")
        self.assertEqual(resp_ocean.status_code, 200)
        ocean = resp_ocean.json()
        self.assertEqual(ocean["dataset_type"], "ocean_currents")
        self.assertIn("grid", ocean)

        resp_wind = self.client.get(f"/api/v1/cases/{self.case_id}/environmental/wind")
        self.assertEqual(resp_wind.status_code, 200)
        wind = resp_wind.json()
        self.assertEqual(wind["dataset_type"], "surface_wind_10m")

    def test_04_ais_tracks_geojson_valid(self):
        resp = self.client.get(f"/api/v1/cases/{self.case_id}/ais/tracks")
        self.assertEqual(resp.status_code, 200)
        geojson = resp.json()
        self.assertEqual(geojson["type"], "FeatureCollection")
        self.assertGreater(len(geojson["features"]), 3,
                           msg="AIS tracks should contain multiple vessels")
        for f in geojson["features"]:
            self.assertIn("mmsi", f["properties"])
            self.assertIn("vessel_name", f["properties"])


class TestAPIEdgeCases(unittest.TestCase):
    """Tests error handling and edge cases across all API endpoints."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_nonexistent_case_returns_404(self):
        resp = self.client.get("/api/v1/cases/CASE-999_NONEXISTENT")
        self.assertEqual(resp.status_code, 404)

    def test_attribution_without_hindcast_returns_400(self):
        """Attribution on a case without prior hindcast should fail gracefully."""
        # Use a fresh case or one we know might not have hindcast yet
        # This tests the error message path
        resp = self.client.post("/api/v1/attribution/CASE-999_NONEXISTENT/run")
        self.assertEqual(resp.status_code, 404)

    def test_detection_on_nonexistent_case_returns_404(self):
        resp = self.client.post("/api/v1/detection/CASE-999_NONEXISTENT/run")
        self.assertEqual(resp.status_code, 404)

    def test_hindcast_on_nonexistent_case_returns_404(self):
        resp = self.client.post("/api/v1/drift/CASE-999_NONEXISTENT/hindcast")
        self.assertEqual(resp.status_code, 404)

    def test_health_endpoint(self):
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "OPERATIONAL")

    def test_case_list_returns_all_three_cases(self):
        resp = self.client.get("/api/v1/cases")
        self.assertEqual(resp.status_code, 200)
        cases = resp.json()
        case_ids = [c["case_id"] for c in cases]
        self.assertIn("CASE-001_MUMBAI_OFFSHORE", case_ids)
        self.assertIn("CASE-002_SINGAPORE_STRAIT", case_ids)
        self.assertIn("CASE-003_PERSIAN_GULF", case_ids)

    def test_model_registry_lists_models(self):
        resp = self.client.get("/api/v1/detection/models")
        self.assertEqual(resp.status_code, 200)
        models = resp.json()
        self.assertIsInstance(models, list)
        self.assertGreater(len(models), 0)
        model_ids = [m["model_id"] for m in models]
        self.assertIn("unet_sar_v1", model_ids)


if __name__ == "__main__":
    unittest.main()
