"""Thin Controller cho health check va danh sach benchmark 4 mo hinh."""
from typing import List
from fastapi import APIRouter, Request

from app.entities.model_info import ModelInfo

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/health")
def health(request: Request):
    registry = request.app.state.model_registry
    loaded = len(registry.get_loaded_repositories())
    total = len(registry.get_repositories())
    return {"status": "ok" if loaded > 0 else "degraded", "loaded_models": loaded, "total_models": total}


@router.get("/models", response_model=List[ModelInfo])
def list_models(request: Request):
    return request.app.state.model_registry.get_model_infos()
