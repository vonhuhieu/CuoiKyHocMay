"""Mapper anh xa du lieu xac suat Softmax -> DTO tra ve cho Frontend."""
from typing import Dict, List
import numpy as np

from app.core.config import EDIBILITY_VI, INEDIBLE, SPECIES_INFO
from app.entities.prediction_result import SingleModelPrediction
from app.entities.species import PredictionItem


class PredictionMapper:
    """Chi lam nhiem vu anh xa bieu dien du lieu, khong chua logic nghiep vu."""

    @staticmethod
    def to_prediction_items(probs: np.ndarray, class_names: List[str], top_k: int = 5) -> List[PredictionItem]:
        k = min(top_k, len(class_names))
        order = np.argsort(-probs)[:k]
        items: List[PredictionItem] = []
        for rank, idx in enumerate(order, start=1):
            sci_name = class_names[int(idx)]
            common_name, edibility = SPECIES_INFO.get(sci_name, ("Unknown", INEDIBLE))
            items.append(
                PredictionItem(
                    rank=rank,
                    scientific_name=sci_name,
                    common_name=common_name,
                    edibility=edibility,
                    edibility_vi=EDIBILITY_VI.get(edibility, "Không xác định"),
                    probability=round(float(probs[int(idx)]) * 100.0, 2),
                )
            )
        return items

    @staticmethod
    def to_single_model_prediction(
        model_cfg: Dict,
        probs: np.ndarray,
        class_names: List[str],
        latency_ms: float,
        top_k: int = 5,
    ) -> SingleModelPrediction:
        items = PredictionMapper.to_prediction_items(probs, class_names, top_k=top_k)
        return SingleModelPrediction(
            model_id=model_cfg["id"],
            model_name=model_cfg["name"],
            family=model_cfg["family"],
            author=model_cfg["author"],
            color=model_cfg["color"],
            input_size=model_cfg["input_size"],
            preprocess=model_cfg["preprocess"],
            test_top1_single=model_cfg["test_top1_single"],
            params_m=model_cfg["params_m"],
            latency_ms=round(float(latency_ms), 1),
            softmax_sum=round(float(probs.sum()), 4),
            top1=items[0],
            top_k=items,
        )
