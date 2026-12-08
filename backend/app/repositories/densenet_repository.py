"""Repository nap va suy luan cho DenseNet-201 (Hieu)."""
from typing import List, Tuple

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms as T

from app.architectures.densenet import densenet201
from app.repositories.base_model_repository import BaseModelRepository


class DenseNetRepository(BaseModelRepository):
    def __init__(self, model_cfg, device):
        super().__init__(model_cfg, device)
        self.transform = None

    def load(self) -> None:
        ck = torch.load(self.ckpt_path, map_location=self.device, weights_only=False)
        model = densenet201(
            num_classes=int(ck["num_classes"]),
            growth_rate=ck.get("growth_rate", 32),
            bn_size=int(ck.get("bn_size", 4)),
            compression=float(ck.get("compression", 0.5)),
            drop_rate=float(ck.get("drop_rate", 0.0)),
            head_dropout=float(ck.get("head_dropout", 0.4)),
            stem_type=ck.get("stem_type", "imagenet"),
        )
        model.load_state_dict(ck["model"], strict=True)
        self.model = model.to(self.device).eval()
        self.class_names = list(ck["class_names"])

        img_size = int(ck.get("img_size", 224))
        resize = int(round(img_size / 0.875))
        self.transform = T.Compose([
            T.Resize(resize),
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
