"""Lop co so cho tung repository nap checkpoint va suy luan 1 mo hinh."""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
from PIL import Image


class BaseModelRepository(ABC):
    """Moi mo hinh co 1 repository rieng chiu trach nhiem load best.pt va suy luan."""

    def __init__(self, model_cfg: Dict, device: torch.device) -> None:
        self.cfg = model_cfg
        self.device = device
        self.ckpt_path: Path = Path(model_cfg["checkpoint_path"])
        self.model: Optional[torch.nn.Module] = None
        self.class_names: List[str] = []
        self.loaded: bool = False
        self.error: Optional[str] = None

    @abstractmethod
    def load(self) -> None:
        """Nap kien truc tu xay dung va trong so best.pt."""

    @abstractmethod
    def predict_proba(self, image: Image.Image, tta: bool = False) -> Tuple[np.ndarray, List[str]]:
        """Tra ve (vector xac suat Softmax 27 lop, danh sach ten lop)."""
