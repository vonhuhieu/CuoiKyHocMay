"""Entrypoint FastAPI cho Website so sanh 4 mo hinh phan loai 27 loai nam."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers.health_controller import router as health_router
from app.controllers.prediction_controller import router as prediction_router
from app.core.config import CORS_ORIGINS
from app.services.model_registry_service import ModelRegistryService
from app.services.prediction_service import PredictionService


@asynccontextmanager
async def lifespan(app: FastAPI):
    registry = ModelRegistryService()
    registry.load_all()
    app.state.model_registry = registry
    app.state.prediction_service = PredictionService(registry)
    yield


app = FastAPI(
    title="Mushroom-27 Multi-Model Comparison API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(prediction_router)
