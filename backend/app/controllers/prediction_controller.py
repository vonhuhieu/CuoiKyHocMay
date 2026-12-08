"""Thin Controller cho du doan dong thoi 4 mo hinh va anh mau demo."""
from typing import List
from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse

from app.entities.prediction_result import ComparePredictionResponse, SampleImageItem

router = APIRouter(prefix="/api", tags=["prediction"])


@router.post("/predict", response_model=ComparePredictionResponse)
async def predict_image(
    request: Request,
    file: UploadFile = File(...),
    tta: bool = Form(False),
    top_k: int = Form(5),
):
    data = await file.read()
    try:
        return request.app.state.prediction_service.predict_from_bytes(
            data=data,
            filename=file.filename or "image.jpg",
            tta=tta,
            top_k=max(1, min(int(top_k), 10)),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/samples", response_model=List[SampleImageItem])
def list_samples(request: Request):
    return request.app.state.prediction_service.list_samples()


@router.get("/samples/{sample_id}/image")
def get_sample_image(sample_id: str, request: Request):
    try:
        path = request.app.state.prediction_service.get_sample_path(sample_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path)


@router.post("/samples/{sample_id}/predict", response_model=ComparePredictionResponse)
def predict_sample(
    sample_id: str,
    request: Request,
    tta: bool = Query(False),
    top_k: int = Query(5),
):
    try:
        return request.app.state.prediction_service.predict_sample(
            sample_id=sample_id,
            tta=tta,
            top_k=max(1, min(int(top_k), 10)),
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
