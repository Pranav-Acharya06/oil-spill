import unittest
import numpy as np
from pathlib import Path
from starlette.testclient import TestClient
from backend.main import app
from backend.modules.module_a_detection.preprocessor import SARPreprocessor
from backend.modules.module_a_detection.models.unet_model import UNetSegmentationModel
from backend.modules.module_a_detection.models.hybrid_detector import HybridTextureDetector
from backend.modules.module_a_detection.model_registry import ModelRegistry
from backend.modules.module_a_detection.characterizer import SpillCharacterizer

class TestModuleA(unittest.TestCase):

    def setUp(self):
        self.preprocessor = SARPreprocessor()
        self.characterizer = SpillCharacterizer()
        self.client = TestClient(app)

    def test_preprocessor_filters_and_normalization(self):
        # Create noisy synthetic SAR patch (50x50)
        img_db = np.random.normal(-12.0, 3.0, (50, 50)).astype(np.float32)
        
        # 1. Lee filter
        lee_filtered = self.preprocessor.apply_lee_filter(img_db, window_size=5)
        self.assertEqual(lee_filtered.shape, (50, 50))
        # Filtered image should have reduced variance
        self.assertLess(np.var(lee_filtered), np.var(img_db) * 1.05)

        # 2. Frost filter
        frost_filtered = self.preprocessor.apply_frost_filter(img_db, window_size=5)
        self.assertEqual(frost_filtered.shape, (50, 50))
        self.assertLess(np.var(frost_filtered), np.var(img_db))

        # 3. Normalization
        norm = self.preprocessor.normalize_for_cnn(lee_filtered, min_db=-30.0, max_db=5.0)
        self.assertGreaterEqual(np.min(norm), 0.0)
        self.assertLessEqual(np.max(norm), 1.0)

    def test_unet_inference_contract(self):
        model = UNetSegmentationModel()
        norm_img = np.random.uniform(0.1, 0.9, (64, 64)).astype(np.float32)
        
        pred_mask, probs = model.predict(norm_img, confidence_threshold=0.5)
        self.assertEqual(pred_mask.shape, (64, 64))
        self.assertEqual(probs.shape, (3, 64, 64))
        # Probability simplex check (sum to ~1.0)
        prob_sum = np.sum(probs, axis=0)
        self.assertTrue(np.allclose(prob_sum, 1.0, atol=1e-4))

    def test_hybrid_detector_inference(self):
        model = HybridTextureDetector()
        norm_img = np.ones((64, 64), dtype=np.float32) * 0.45
        # Place dark spot (oil spill candidate)
        norm_img[20:35, 20:35] = 0.15
        
        pred_mask, probs = model.predict(norm_img)
        self.assertEqual(pred_mask.shape, (64, 64))
        self.assertEqual(probs.shape, (5, 64, 64))
        # Dark spot should trigger oil class (1)
        self.assertEqual(pred_mask[25, 25], 1)

    def test_model_registry_switching(self):
        registry = ModelRegistry()
        models = registry.list_models()
        self.assertGreaterEqual(len(models), 2)
        
        # Test switching
        registry.set_active_model("hybrid_texture_v1")
        active = registry.get_model()
        self.assertIsInstance(active, HybridTextureDetector)

    def test_spill_characterization_and_age(self):
        # Create mask with synthetic spill slick
        mask = np.zeros((100, 100), dtype=np.uint8)
        mask[30:70, 40:60] = 1 # 40x20 spill slick = 800 pixels
        
        bbox = [18.5, 72.0, 19.5, 73.0]
        results = self.characterizer.characterize_spill(mask, bbox, pixel_res_m=10.0)
        
        self.assertEqual(results["total_slicks_detected"], 1)
        self.assertGreater(results["total_spill_area_sqkm"], 0.0)
        
        primary = results["primary_slick"]
        self.assertIsNotNone(primary)
        self.assertIn("centroid", primary)
        self.assertIn("age_estimate", primary)
        self.assertIn("weathering_stage", primary["age_estimate"])
        self.assertIn("estimated_age_hours_range", primary["age_estimate"])

    def test_api_detection_pipeline_run(self):
        response = self.client.post("/api/v1/detection/CASE-001_MUMBAI_OFFSHORE/run", json={
            "model_id": "unet_sar_v1",
            "filter_type": "lee",
            "filter_window": 5,
            "confidence_threshold": 0.40
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "SUCCESS")
        self.assertIn("summary", data)
        self.assertGreater(data["summary"]["total_slicks_detected"], 0)
        
        # Verify polygon endpoint
        resp_poly = self.client.get("/api/v1/detection/CASE-001_MUMBAI_OFFSHORE/polygons")
        self.assertEqual(resp_poly.status_code, 200)
        self.assertEqual(resp_poly.json()["type"], "FeatureCollection")

        # Verify mask PNG endpoint
        resp_mask = self.client.get("/api/v1/detection/CASE-001_MUMBAI_OFFSHORE/mask-image")
        self.assertEqual(resp_mask.status_code, 200)
        self.assertEqual(resp_mask.headers["content-type"], "image/png")

        # Verify persisted summary endpoint
        resp_summary = self.client.get("/api/v1/detection/CASE-001_MUMBAI_OFFSHORE/summary")
        self.assertEqual(resp_summary.status_code, 200)
        self.assertEqual(resp_summary.json()["case_id"], "CASE-001_MUMBAI_OFFSHORE")

        # Verify unknown model_id returns 400
        resp_bad_model = self.client.post("/api/v1/detection/CASE-001_MUMBAI_OFFSHORE/run", json={"model_id": "nonexistent_model"})
        self.assertEqual(resp_bad_model.status_code, 400)

if __name__ == "__main__":
    unittest.main()
