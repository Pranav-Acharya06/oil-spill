import unittest
from starlette.testclient import TestClient
from backend.main import app

class TestAPIModule0(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_root_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "OPERATIONAL")

    def test_list_cases(self):
        response = self.client.get("/api/v1/cases")
        self.assertEqual(response.status_code, 200)
        cases = response.json()
        self.assertIsInstance(cases, list)
        self.assertGreaterEqual(len(cases), 3)

    def test_get_case_detail(self):
        response = self.client.get("/api/v1/cases/CASE-001_MUMBAI_OFFSHORE")
        self.assertEqual(response.status_code, 200)
        case = response.json()
        self.assertEqual(case["case_id"], "CASE-001_MUMBAI_OFFSHORE")
        self.assertIn("sar", case["artifacts"])

    def test_validate_case(self):
        response = self.client.post("/api/v1/cases/CASE-001_MUMBAI_OFFSHORE/validate")
        self.assertEqual(response.status_code, 200)
        report = response.json()
        self.assertIn("overall_status", report)
        self.assertIn("readiness_score", report)
        self.assertEqual(report["overall_status"], "READY")
        self.assertEqual(report["readiness_score"], 100)

    def test_ais_tracks_and_positions(self):
        # GeoJSON tracks
        response = self.client.get("/api/v1/cases/CASE-001_MUMBAI_OFFSHORE/ais/tracks")
        self.assertEqual(response.status_code, 200)
        geojson = response.json()
        self.assertEqual(geojson["type"], "FeatureCollection")
        self.assertGreater(len(geojson["features"]), 0)

        # Spatio-temporal query
        response_query = self.client.get(
            "/api/v1/cases/CASE-001_MUMBAI_OFFSHORE/ais/positions"
            "?lat=18.95&lon=72.48&radius_km=30.0&start_time=2026-08-15T08:00:00Z&end_time=2026-08-15T12:00:00Z"
        )
        self.assertEqual(response_query.status_code, 200)
        records = response_query.json()
        self.assertIsInstance(records, list)
        self.assertGreater(len(records), 0)

    def test_environmental_endpoints(self):
        # Currents
        resp_curr = self.client.get("/api/v1/cases/CASE-001_MUMBAI_OFFSHORE/environmental/currents")
        self.assertEqual(resp_curr.status_code, 200)
        self.assertEqual(resp_curr.json()["dataset_type"], "ocean_currents")

        # Wind
        resp_wind = self.client.get("/api/v1/cases/CASE-001_MUMBAI_OFFSHORE/environmental/wind")
        self.assertEqual(resp_wind.status_code, 200)
        self.assertEqual(resp_wind.json()["dataset_type"], "surface_wind_10m")

    def test_postgis_schema_endpoint(self):
        response = self.client.get("/api/v1/cases/system/postgis-schema")
        self.assertEqual(response.status_code, 200)
        sql = response.json()["sql"]
        self.assertIn("CREATE EXTENSION IF NOT EXISTS postgis;", sql)

if __name__ == "__main__":
    unittest.main()
