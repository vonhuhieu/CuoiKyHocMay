"""Thuc the thong tin benchmark va trang thai nap cua tung mo hinh."""
from typing import Optional
from pydantic import BaseModel


class ModelInfo(BaseModel):
    id: str
    name: str
    family: str
    author: str
    loaded: bool
    error: Optional[str] = None
    device: str
    params_m: float
    checkpoint_mb: float
    input_size: int
    preprocess: str
    val_top1: float
    test_top1_single: float
    test_top1_tta: float
    test_top5: float
    macro_f1: float
    edible_vs_not_acc: Optional[float] = None
    dangerous_errors: Optional[int] = None
    best_epoch: int
    epochs_trained: int
    color: str
