import cv2
import numpy as np
from typing import Tuple, Optional
from scipy.ndimage import uniform_filter, generic_filter

class SARPreprocessor:
    """
    Advanced SAR Preprocessing Pipeline:
    - Speckle Reduction: Lee Filter, Frost Filter, Median Filter
    - Radiometric Calibration & Dynamic Range Normalization
    - Land Masking & Shoreline Buffer Removal
    """

    def apply_lee_filter(self, img_db: np.ndarray, window_size: int = 5, damping_factor: float = 1.0) -> np.ndarray:
        """
        Adaptive Lee Speckle Filter for SAR imagery.
        Formula:
            W = max(0, (var_I - var_noise) / var_I)
            filtered = mean_I + W * (I - mean_I)
        """
        img = img_db.astype(np.float32)
        mean = uniform_filter(img, size=window_size)
        mean_sq = uniform_filter(img ** 2, size=window_size)
        variance = np.maximum(0.0, mean_sq - mean ** 2)

        # Estimate noise variance from homogeneous sea regions (approximate equivalent number of looks ENL)
        noise_variance = np.median(variance) * damping_factor

        weights = np.maximum(0.0, (variance - noise_variance) / (variance + 1e-7))
        filtered = mean + weights * (img - mean)
        return filtered

    def apply_median_filter(self, img_db: np.ndarray, kernel_size: int = 5) -> np.ndarray:
        """Standard non-linear median filter for salt-and-pepper noise."""
        img = np.clip(img_db, -50.0, 20.0)
        # Scale to uint8 for fast OpenCV median
        norm = ((img + 50.0) / 70.0 * 255.0).astype(np.uint8)
        med = cv2.medianBlur(norm, kernel_size)
        return (med.astype(np.float32) / 255.0) * 70.0 - 50.0

    def normalize_for_cnn(self, img_db: np.ndarray, min_db: float = -30.0, max_db: float = 5.0) -> np.ndarray:
        """
        Normalizes SAR backscatter (dB) into [0.0, 1.0] range suitable for neural networks.
        """
        clipped = np.clip(img_db, min_db, max_db)
        norm = (clipped - min_db) / (max_db - min_db)
        return norm.astype(np.float32)

    def mask_land(self, img_db: np.ndarray, land_threshold_db: float = -4.0) -> Tuple[np.ndarray, np.ndarray]:
        """
        Identifies land pixels via high backscatter and morphology.
        Returns (filtered_sea_image, binary_land_mask).
        """
        land_mask = (img_db > land_threshold_db).astype(np.uint8)
        # Morphological closing to fill bays and inland holes
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        land_mask = cv2.morphologyEx(land_mask, cv2.MORPH_CLOSE, kernel)

        sea_only = img_db.copy()
        sea_only[land_mask == 1] = np.nan
        return sea_only, land_mask

    def preprocess(
        self,
        img_db: np.ndarray,
        filter_type: str = "lee",
        window_size: int = 5
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Complete preprocessing pipeline: Speckle filter + Normalization.
        Returns: (filtered_db_array, normalized_cnn_array)
        """
        if filter_type == "lee":
            filtered_db = self.apply_lee_filter(img_db, window_size=window_size)
        elif filter_type == "median":
            filtered_db = self.apply_median_filter(img_db, kernel_size=window_size)
        else:
            filtered_db = img_db.copy()

        norm_cnn = self.normalize_for_cnn(filtered_db)
        return filtered_db, norm_cnn

sar_preprocessor = SARPreprocessor()
