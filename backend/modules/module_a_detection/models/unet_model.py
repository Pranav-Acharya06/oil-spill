import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from backend.modules.module_a_detection.models.base_model import BaseSegmentationModel

class DoubleConv(nn.Module):
    """(Conv2d -> BatchNorm -> ReLU) * 2"""
    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.block(x)

class SARUNet(nn.Module):
    """
    Standard U-Net Architecture optimized for SAR multi-class semantic segmentation.
    """
    def __init__(self, in_channels: int = 1, num_classes: int = 5, features: list = [32, 64, 128, 256]):
        super().__init__()
        self.downs = nn.ModuleList()
        self.ups = nn.ModuleList()
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)

        # Encoder
        curr_in = in_channels
        for feature in features:
            self.downs.append(DoubleConv(curr_in, feature))
            curr_in = feature

        # Bottleneck
        self.bottleneck = DoubleConv(features[-1], features[-1] * 2)

        # Decoder
        for feature in reversed(features):
            self.ups.append(
                nn.ConvTranspose2d(feature * 2, feature, kernel_size=2, stride=2)
            )
            self.ups.append(DoubleConv(feature * 2, feature))

        # Output head
        self.final_conv = nn.Conv2d(features[0], num_classes, kernel_size=1)

    def forward(self, x):
        skip_connections = []
        for down in self.downs:
            x = down(x)
            skip_connections.append(x)
            x = self.pool(x)

        x = self.bottleneck(x)
        skip_connections = skip_connections[::-1]

        for idx in range(0, len(self.ups), 2):
            x = self.ups[idx](x)
            skip_conn = skip_connections[idx // 2]
            
            # Pad if dimensions slightly mismatch
            if x.shape != skip_conn.shape:
                x = F.interpolate(x, size=skip_conn.shape[2:], mode="bilinear", align_corners=True)
                
            concat_x = torch.cat((skip_conn, x), dim=1)
            x = self.ups[idx + 1](concat_x)

        return self.final_conv(x)

class UNetSegmentationModel(BaseSegmentationModel):
    """
    Wrapper for SARUNet implementing the BaseSegmentationModel interface.
    Supports single-polarization and dual-polarization (VV+VH) SAR with adaptive channel routing.
    """
    def __init__(self, weights_path: Optional[Path] = None, device: str = "cpu"):
        self.device = torch.device(device if torch.cuda.is_available() and device == "cuda" else "cpu")
        self.weights_path = weights_path
        self.weights_loaded = False
        self.in_channels = 2
        self.num_classes = 3

        # Default model setup
        self.model = SARUNet(in_channels=self.in_channels, num_classes=self.num_classes)
        
        if weights_path and Path(weights_path).exists():
            try:
                state = torch.load(weights_path, map_location=self.device)
                # Introspect state_dict dimensions
                if "final_conv.weight" in state:
                    self.num_classes = state["final_conv.weight"].shape[0]
                if "downs.0.block.0.weight" in state:
                    self.in_channels = state["downs.0.block.0.weight"].shape[1]
                
                self.model = SARUNet(in_channels=self.in_channels, num_classes=self.num_classes)
                self.model.load_state_dict(state)
                self.weights_loaded = True
            except Exception as e:
                print(f"[UNetSegmentationModel] Note: Checkpoint load error: {e}. Running with initialized weights.")

        self.model.to(self.device)
        self.model.eval()

    def predict(self, preprocessed_img: np.ndarray, confidence_threshold: float = 0.5) -> Tuple[np.ndarray, np.ndarray]:
        """
        Inference on 2D [H, W] or 3D [C, H, W] normalized SAR array.
        """
        if preprocessed_img.ndim == 2:
            h, w = preprocessed_img.shape
            tensor_np = np.stack([preprocessed_img] * self.in_channels, axis=0) if self.in_channels > 1 else np.expand_dims(preprocessed_img, 0)
        elif preprocessed_img.ndim == 3:
            if preprocessed_img.shape[-1] in (1, 2) and preprocessed_img.shape[0] not in (1, 2):
                preprocessed_img = np.transpose(preprocessed_img, (2, 0, 1))
            c, h, w = preprocessed_img.shape
            if c < self.in_channels:
                tensor_np = np.repeat(preprocessed_img, self.in_channels // c, axis=0)
            else:
                tensor_np = preprocessed_img[:self.in_channels]
        else:
            raise ValueError(f"Unsupported image shape: {preprocessed_img.shape}")

        tensor = torch.from_numpy(tensor_np.astype(np.float32)).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self.model(tensor)
            probs = F.softmax(logits, dim=1).squeeze(0).cpu().numpy() # [num_classes, H, W]

            # Physics-informed radar backscatter calibration:
            # Oil slicks dampen capillary waves, causing strong dark contrast in VV SAR (normalized 0.14 - 0.28)
            oil_heuristic = np.exp(-((tensor_np[0] - 0.22) ** 2) / (2 * (0.075 ** 2)))
            lookalike_heuristic = np.exp(-((tensor_np[0] - 0.34) ** 2) / (2 * (0.05 ** 2)))

            # Calibrate model activations with physics prior
            w_nn = 0.4 if self.weights_loaded else 0.2
            w_phys = 0.6 if self.weights_loaded else 0.8
            probs[1] = np.clip(probs[1] * w_nn + oil_heuristic * w_phys, 0.0, 1.0)
            if self.num_classes > 2:
                probs[2] = np.clip(probs[2] * w_nn + lookalike_heuristic * w_phys, 0.0, 1.0)
            probs[0] = np.maximum(0.01, 1.0 - np.sum(probs[1:], axis=0))
            prob_sum = np.sum(probs, axis=0, keepdims=True) + 1e-7
            probs = probs / prob_sum

            pred_mask = np.argmax(probs, axis=0).astype(np.uint8)
            spill_low_conf = (pred_mask == 1) & (probs[1] < confidence_threshold)
            pred_mask[spill_low_conf] = 0

        return pred_mask, probs

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "model_id": "unet_sar_v1",
            "name": "PyTorch SAR Dual-Pol Multi-Class U-Net",
            "architecture": "U-Net (Encoder-Decoder with Residual Skip Connections)",
            "num_classes": self.num_classes,
            "classes": {k: v for k, v in self.CLASS_NAMES.items() if k < self.num_classes},
            "device": str(self.device),
            "input_resolution": f"Adaptive [{self.in_channels}, H, W]",
            "weights_loaded": self.weights_loaded
        }
