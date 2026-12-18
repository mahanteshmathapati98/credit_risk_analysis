from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from ...database.session import get_db
from ...services.model_service import ModelService
from ...schemas.model import (
    TrainModelRequest, ModelSummary, ModelDetail, CompareModelsResponse
)
from ...schemas.prediction import ModelInputSchemaResponse

router = APIRouter(prefix="/models", tags=["Models"])

@router.post("/train")
def train_model(req: TrainModelRequest, db: Session = Depends(get_db)):
    record = ModelService.train_model(db, req)
    return {
        "id": record.id,
        "name": record.name,
        "algorithm": record.algorithm,
        "accuracy": record.accuracy,
        "f1_macro": record.f1_macro,
        "precision_macro": record.precision_macro,
        "recall_macro": record.recall_macro,
        "classes": record.get_classes(),
        "created_at": record.created_at,
        "message": f"Successfully trained {record.algorithm} with accuracy {record.accuracy * 100:.1f}%"
    }

@router.get("", response_model=List[ModelSummary])
def list_models(db: Session = Depends(get_db)):
    records = ModelService.list_models(db)
    # Serialize classes from JSON string
    res = []
    for r in records:
        res.append({
            "id": r.id,
            "name": r.name,
            "algorithm": r.algorithm,
            "dataset_id": r.dataset_id,
            "dataset_name": r.dataset_name,
            "target_column": r.target_column,
            "classes": r.get_classes(),
            "imbalance_strategy": r.imbalance_strategy,
            "test_size": r.test_size,
            "accuracy": r.accuracy,
            "precision_macro": r.precision_macro,
            "recall_macro": r.recall_macro,
            "f1_macro": r.f1_macro,
            "created_at": r.created_at
        })
    return res

@router.get("/{model_id}")
def get_model(model_id: int, db: Session = Depends(get_db)):
    r = ModelService.get_by_id(db, model_id)
    return {
        "id": r.id,
        "name": r.name,
        "algorithm": r.algorithm,
        "dataset_id": r.dataset_id,
        "dataset_name": r.dataset_name,
        "target_column": r.target_column,
        "feature_columns": r.get_feature_columns(),
        "classes": r.get_classes(),
        "hyperparameters": r.get_hyperparameters(),
        "imbalance_strategy": r.imbalance_strategy,
        "test_size": r.test_size,
        "accuracy": r.accuracy,
        "precision_macro": r.precision_macro,
        "recall_macro": r.recall_macro,
        "f1_macro": r.f1_macro,
        "metrics": r.get_metrics(),
        "feature_importance": r.get_feature_importance(),
        "created_at": r.created_at
    }

@router.get("/{model_id}/evaluation")
def get_model_evaluation(model_id: int, db: Session = Depends(get_db)):
    r = ModelService.get_by_id(db, model_id)
    return {
        "model_id": r.id,
        "model_name": r.name,
        "algorithm": r.algorithm,
        "metrics": r.get_metrics(),
        "classes": r.get_classes()
    }

@router.get("/{model_id}/feature-importance")
def get_model_feature_importance(model_id: int, db: Session = Depends(get_db)):
    r = ModelService.get_by_id(db, model_id)
    return {
        "model_id": r.id,
        "model_name": r.name,
        "algorithm": r.algorithm,
        "features": r.get_feature_importance()
    }

@router.get("/{model_id}/schema", response_model=ModelInputSchemaResponse)
def get_model_schema(model_id: int, db: Session = Depends(get_db)):
    return ModelService.get_input_schema(db, model_id)
