from pathlib import Path
from typing import Dict, Any, List, Optional
from backend.core.config import settings
from backend.modules.module_a_detection.models.base_model import BaseSegmentationModel
from backend.modules.module_a_detection.models.unet_model import UNetSegmentationModel
from backend.modules.module_a_detection.models.hybrid_detector import HybridTextureDetector

class ModelRegistry:
    """
    Pluggable Model Registry:
    Allows one-click dynamic model switching across PyTorch U-Net, DeepLab, Hybrid, or custom checkpoints.
    """

    def __init__(self):
        self._models: Dict[str, BaseSegmentationModel] = {}
        self._active_model_id = "unet_sar_v1"
        self._initialize_default_models()

    def _initialize_default_models(self):
        # 1. PyTorch Multi-Class U-Net
        unet_weights = settings.CHECKPOINTS_DIR / "sar_unet_best.pt"
        self._models["unet_sar_v1"] = UNetSegmentationModel(
            weights_path=unet_weights if unet_weights.exists() else None
        )

        # 2. Classical Hybrid Texture & Otsu Detector
        self._models["hybrid_texture_v1"] = HybridTextureDetector()

    def register_custom_model(self, model_id: str, model_instance: BaseSegmentationModel):
        self._models[model_id] = model_instance

    def get_model(self, model_id: Optional[str] = None) -> BaseSegmentationModel:
        target_id = model_id or self._active_model_id
        if target_id not in self._models:
            raise KeyError(f"Model '{target_id}' not found in registry. Available: {list(self._models.keys())}")
        return self._models[target_id]

    def set_active_model(self, model_id: str):
        if model_id not in self._models:
            raise KeyError(f"Cannot set active model to unknown '{model_id}'")
        self._active_model_id = model_id

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {
                **m.get_model_info(),
                "is_active": (mid == self._active_model_id)
            }
            for mid, m in self._models.items()
        ]

model_registry = ModelRegistry()
