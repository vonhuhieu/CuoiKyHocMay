"""Thuc the ket qua du doan don le va bang so sanh dong thoi 4 mo hinh."""
from typing import List, Optional
from pydantic import BaseModel

from app.entities.species import PredictionItem


class SingleModelPrediction(BaseModel):
    model_id: str
    model_name: str
    family: str
    author: str
    color: str
    input_size: int
    preprocess: str
    test_top1_single: float
    params_m: float
    latency_ms: float
    softmax_sum: float
    top1: PredictionItem
    top_k: List[PredictionItem]
    error: Optional[str] = None


class ConsensusSummary(BaseModel):
    agreed_species: str
    common_name: str
    edibility: str
    edibility_vi: str
    vote_count: int
    total_models: int
    avg_confidence: float
    any_poisonous_warning: bool
    any_inedible_warning: bool
    fastest_model: str
    fastest_latency_ms: float
    highest_confidence_model: str
    highest_confidence: float


class ComparePredictionResponse(BaseModel):
    filename: str
    image_width: int
    image_height: int
    tta: bool
    total_latency_ms: float
    consensus: ConsensusSummary
    results: List[SingleModelPrediction]


class SampleImageItem(BaseModel):
    id: str
    species: str
    common_name: str
    edibility: str
    edibility_vi: str
    filename: str
    image_url: str
