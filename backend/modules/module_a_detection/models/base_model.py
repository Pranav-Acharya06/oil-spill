from abc import ABC, abstractmethod
import numpy as np
from typing import Dict, Any, Tuple

class BaseSegmentationModel(ABC):
    """
    Abstract Base Interface for SAR Oil Spill Segmentation Models.
    Enables pluggable switching between U-Net, DeepLabv3+, SegFormer, or Classical detectors.
    """

    CLASS_NAMES = {
        0: "Sea Surface",
        1: "Oil Spill Slick",
        2: "Look-alike (Low Wind / Biogenic)",
        3: "Ship / Marine Vessel",
        4: "Land / Coastline"
    }

    @abstractmethod
    def predict(self, preprocessed_img: np.ndarray, confidence_threshold: float = 0.5) -> Tuple[np.ndarray, np.ndarray]:
        """
        Runs segmentation inference.
        Args:
            preprocessed_img: Normalized SAR input array [H, W] or [C, H, W] in [0, 1] range.
            confidence_threshold: Probability threshold for positive oil spill classification.
        Returns:
            (predicted_class_mask [H, W], probability_map [Classes, H, W])
        """
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Returns model metadata, architecture description, and supported classes."""
        pass
