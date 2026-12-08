"""Repository nap va suy luan cho Res2Net50-v1b-CBAM (Duyen)."""
from typing import List, Tuple

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps
from torchvision import transforms as T

from app.architectures.res2net_cbam import Res2Net50v1bCBAM
from app.repositories.base_model_repository import BaseModelRepository


class ResizePad:
    """Tien xu ly chuan cua Res2Net50-v1b-CBAM: giu ty le khung hinh va pad mau mean tap train."""

    def __init__(self, size: int, fill: Tuple[int, int, int]) -> None:
        self.size = int(size)
        self.fill = tuple(int(v) for v in fill)

    def __call__(self, img: Image.Image) -> Image.Image:
        w, h = img.size
        scale = self.size / max(w, h)
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        img = img.resize((nw, nh), Image.Resampling.BICUBIC)
        dx, dy = self.size - nw, self.size - nh
        return ImageOps.expand(img, (dx // 2, dy // 2, dx - dx // 2, dy - dy // 2), fill=self.fill)


class Res2NetRepository(BaseModelRepository):
    def __init__(self, model_cfg, device):
        super().__init__(model_cfg, device)
        self.transform = None

    def load(self) -> None:
        ck = torch.load(self.ckpt_path, map_location=self.device, weights_only=False)
        hp = ck.get("hp", {})
        self.class_names = list(ck["classes"])
        model = Res2Net50v1bCBAM(
            num_classes=int(ck.get("num_classes", len(self.class_names))),
            dropout=float(hp.get("dropout", 0.30)),
            drop_path=float(hp.get("drop_path", 0.10)),
        )
        model.load_state_dict(ck["model_state"], strict=True)
        self.model = model.to(self.device).eval()

        img_size = int(ck.get("image_size", 256))
        pad_rgb = tuple(int(v) for v in ck.get("pad_rgb", (101, 91, 72)))
        self.transform = T.Compose([
            ResizePad(img_size, pad_rgb),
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
