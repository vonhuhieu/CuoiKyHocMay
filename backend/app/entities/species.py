"""Thuc the du lieu cho loai nam va muc du doan Top-K."""
from pydantic import BaseModel


class PredictionItem(BaseModel):
    rank: int
    scientific_name: str
    common_name: str
    edibility: str
    edibility_vi: str
    probability: float  # 0..100 (%)
