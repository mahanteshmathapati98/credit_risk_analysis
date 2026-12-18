from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from ...database.session import get_db
from ...services.prediction_service import PredictionService
from ...schemas.prediction import PredictRequest, PredictResponse, PredictionItem

router = APIRouter(prefix="/predictions", tags=["Predictions"])

@router.post("", response_model=PredictResponse)
def create_prediction(req: PredictRequest, db: Session = Depends(get_db)):
    rec = PredictionService.predict(db, req)
    return {
        "reference_id": rec.reference_id,
        "applicant_name": rec.applicant_name,
        "model_id": rec.model_id,
        "model_name": rec.model_name,
        "predicted_class": rec.predicted_class,
        "confidence": rec.confidence,
        "probabilities": rec.get_probabilities(),
        "key_factors": rec.get_key_factors(),
        "created_at": rec.created_at
    }

@router.get("")
def list_predictions(
    search: Optional[str] = Query(None),
    risk_class: Optional[str] = Query(None),
    model_id: Optional[int] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    records = PredictionService.list_predictions(db, search, risk_class, model_id, limit)
    res = []
    for r in records:
        res.append({
            "id": r.id,
            "reference_id": r.reference_id,
            "applicant_name": r.applicant_name,
            "model_id": r.model_id,
            "model_name": r.model_name,
            "predicted_class": r.predicted_class,
            "confidence": r.confidence,
            "probabilities": r.get_probabilities(),
            "key_factors": r.get_key_factors(),
            "applicant_data": r.get_applicant_data(),
            "created_at": r.created_at
        })
    return res

@router.get("/export/csv")
def export_predictions_csv(db: Session = Depends(get_db)):
    return PredictionService.export_csv(db)

@router.get("/{prediction_id}")
def get_prediction(prediction_id: int, db: Session = Depends(get_db)):
    r = PredictionService.get_by_id(db, prediction_id)
    return {
        "id": r.id,
        "reference_id": r.reference_id,
        "applicant_name": r.applicant_name,
        "model_id": r.model_id,
        "model_name": r.model_name,
        "predicted_class": r.predicted_class,
        "confidence": r.confidence,
        "probabilities": r.get_probabilities(),
        "key_factors": r.get_key_factors(),
        "applicant_data": r.get_applicant_data(),
        "created_at": r.created_at
    }

@router.delete("/{prediction_id}")
def delete_prediction(prediction_id: int, db: Session = Depends(get_db)):
    return PredictionService.delete(db, prediction_id)
