import unittest
from starlette.testclient import TestClient
from backend.main import app
from backend.modules.module_c_attribution.spatiotemporal_filter import spatiotemporal_filter
from backend.modules.module_c_attribution.scoring_engine import attribution_scorer
from backend.modules.module_c_attribution.evidence_builder import forensic_builder

class TestModuleC(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_attribution_scorer_factors(self):
        # Create synthetic suspect vessel with anomaly
        vessel = {
            "mmsi": 538009871,
            "imo": 9412034,
            "vessel_name": "MT Ocean Phantom",
            "vessel_type": "Tanker - Crude Oil",
            "min_distance_to_origin_km": 0.45,
            "is_suspect_seed": True,
            "trajectory": [
                {"timestamp": "2026-08-15T08:00:00Z", "latitude": 18.85, "longitude": 72.35, "sog": 14.8, "cog": 45.0},
                {"timestamp": "2026-08-15T08:20:00Z", "latitude": 18.90, "longitude": 72.40, "sog": 14.5, "cog": 45.0},
                # Gap between 08:20 and 09:20 (60 mins dark period across 09:00 origin)
                {"timestamp": "2026-08-15T09:20:00Z", "latitude": 18.95, "longitude": 72.48, "sog": 3.2, "cog": 50.0},
                {"timestamp": "2026-08-15T09:40:00Z", "latitude": 19.00, "longitude": 72.53, "sog": 14.2, "cog": 45.0}
            ]
        }

        origin_centroid = {"latitude": 18.95, "longitude": 72.48}
        scored = attribution_scorer.score_vessel(
            vessel=vessel,
            origin_centroid=origin_centroid,
            estimated_origin_time_iso="2026-08-15T09:00:00Z",
            origin_window_start_iso="2026-08-15T08:15:00Z",
            origin_window_end_iso="2026-08-15T09:45:00Z"
        )

        self.assertGreaterEqual(scored["composite_score"], 80.0)
        self.assertEqual(scored["verdict"], "PRIMARY SUSPECT")
        scorecard = scored["scorecard"]
        self.assertGreater(scorecard["proximity"]["score"], 90.0)
        self.assertGreater(scorecard["speed_anomaly"]["score"], 80.0)
        self.assertGreater(scorecard["ais_gap"]["score"], 80.0)
        self.assertEqual(scorecard["vessel_type"]["score"], 100.0)

    def test_end_to_end_ground_truth_suspect_recovery(self):
        """
        Critical Milestone Verification:
        Runs Detection -> Hindcast -> Attribution on CASE-001_MUMBAI_OFFSHORE.
        Asserts that the seeded suspect 'MT Ocean Phantom' is recovered at Rank 1.
        """
        case_id = "CASE-001_MUMBAI_OFFSHORE"

        # 1. Run Detection
        resp_det = self.client.post(f"/api/v1/detection/{case_id}/run")
        self.assertEqual(resp_det.status_code, 200)

        # 2. Run Hindcast
        resp_hind = self.client.post(f"/api/v1/drift/{case_id}/hindcast", json={
            "hindcast_hours": 4.0,
            "num_particles": 60
        })
        self.assertEqual(resp_hind.status_code, 200)

        # 3. Run Attribution
        resp_attr = self.client.post(f"/api/v1/attribution/{case_id}/run")
        self.assertEqual(resp_attr.status_code, 200)
        attr_data = resp_attr.json()

        self.assertEqual(attr_data["status"], "SUCCESS")
        ranked = attr_data["ranked_suspects"]
        self.assertGreater(len(ranked), 0)

        # Assert Rank 1 is the seeded suspect
        rank_1_vessel = ranked[0]
        self.assertEqual(rank_1_vessel["rank"], 1)
        self.assertEqual(rank_1_vessel["mmsi"], 538009871)
        self.assertEqual(rank_1_vessel["vessel_name"], "MT Ocean Phantom")
        self.assertGreaterEqual(rank_1_vessel["composite_score"], 80.0)
        self.assertEqual(rank_1_vessel["verdict"], "PRIMARY SUSPECT")

        # 4. Verify Investigation Dossier Report Endpoint
        resp_rep = self.client.get(f"/api/v1/attribution/{case_id}/report")
        self.assertEqual(resp_rep.status_code, 200)
        dossier = resp_rep.json()
        self.assertIn("incident_summary", dossier)
        self.assertIn("forensic_timeline_events", dossier)
        self.assertGreater(len(dossier["forensic_timeline_events"]), 0)

if __name__ == "__main__":
    unittest.main()
