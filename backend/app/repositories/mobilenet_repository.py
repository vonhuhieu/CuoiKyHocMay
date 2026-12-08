"""Repository nap va suy luan cho MobileNetV4-Conv-Medium-SE (Oanh)."""
from typing import List, Tuple

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms as T

from app.architectures.mobilenetv4 import MobileNetV4ConvMediumSE
from app.repositories.base_model_repository import BaseModelRepository


class MobileNetRepository(BaseModelRepository):
    def __init__(self, model_cfg, device):
        super().__init__(model_cfg, device)
        self.transform = None

    def load(self) -> None:
        ck = torch.load(self.ckpt_path, map_location=self.device, weights_only=False)
        hp = ck.get("hp", {})
        self.class_names = list(ck["classes"])
        model = MobileNetV4ConvMediumSE(
            num_classes=len(self.class_names),
            dropout=float(hp.get("dropout", 0.30)),
            drop_path_rate=0.0,
            num_ms_dropouts=int(hp.get("num_ms_dropouts", 5)),
        )
        model.load_state_dict(ck["model_state"], strict=True)
        self.model = model.to(self.device).eval()

        img_size = int(ck.get("image_size", 256))
        crop_pct = float(ck.get("eval_crop_pct", 0.875))
        resize_short = int(round(img_size / crop_pct))
        self.transform = T.Compose([
            T.Resize(resize_short, interpolation=T.InterpolationMode.BICUBIC),
            T.CenterCrop(img_size),
            T.ToTensor(),
            T.Normalize(tuple(ck["mean"]), tuple(ck["std"])),
        ])
        self.loaded = True

    @torch.inference_mode()
    def predict_proba(self, image: Image.Image, tta: bool = False) -> Tuple[np.ndarray, List[str]]:
        x = self.transform(image).unsqueeze(0).to(self.device)
        p = F.softmax(self.model(x).float(), dim=1)
        if tta:
            p = (p + F.softmax(self.model(torch.flip(x, dims=[3])).float(), dim=1)) / 2.0
        return p[0].cpu().numpy(), self.class_names
