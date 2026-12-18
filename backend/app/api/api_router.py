from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database.session import get_db
from ..services.prediction_service import PredictionService
from ..services.model_service import ModelService
from ..schemas.prediction import PredictRequest, PredictResponse

from .endpoints import health, dashboard, datasets, models, predictions

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(dashboard.router)
api_router.include_router(datasets.router)
api_router.include_router(models.router)
api_router.include_router(predictions.router)

# Direct aliases as requested in API specification
@api_router.post("/predict", response_model=PredictResponse, tags=["Predictions"])
def direct_predict(req: PredictRequest, db: Session = Depends(get_db)):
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

@api_router.get("/compare-models", tags=["Models"])
def direct_compare_models(db: Session = Depends(get_db)):
    return ModelService.compare_models(db)
