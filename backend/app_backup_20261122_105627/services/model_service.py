import os
import json
import uuid
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from ..core.config import settings
from ..models.entities import TrainedModelRecord, DatasetRecord
from ..ml.trainer import ModelTrainingPipeline
from ..ml.adapters import get_adapter_for_dataset
from ..schemas.model import TrainModelRequest

class ModelService:

    @staticmethod
    def list_models(db: Session) -> List[TrainedModelRecord]:
        return db.query(TrainedModelRecord).order_by(TrainedModelRecord.created_at.desc()).all()

    @staticmethod
    def get_by_id(db: Session, model_id: int) -> TrainedModelRecord:
        record = db.query(TrainedModelRecord).filter(TrainedModelRecord.id == model_id).first()
        if not record:
            raise HTTPException(status_code=404, detail=f"Model with ID {model_id} not found.")
        return record

    @staticmethod
    def train_model(db: Session, req: TrainModelRequest) -> TrainedModelRecord:
        dataset = db.query(DatasetRecord).filter(DatasetRecord.id == req.dataset_id).first()
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Dataset with ID {req.dataset_id} not found.")

        if not os.path.exists(dataset.file_path):
            raise HTTPException(status_code=404, detail="Dataset file missing on disk.")

        df = pd.read_csv(dataset.file_path)

        # Validate target column
        if req.target_column not in df.columns:
            raise HTTPException(status_code=400, detail=f"Target column '{req.target_column}' not found in dataset.")

        # Validate feature columns
        missing_features = [col for col in req.feature_columns if col not in df.columns]
        if missing_features:
            raise HTTPException(status_code=400, detail=f"Features not found in dataset: {', '.join(missing_features)}")

        if len(req.feature_columns) == 0:
            raise HTTPException(status_code=400, detail="At least one feature column must be selected.")

        # Apply label strategy if specified
        if req.label_strategy in ["binary", "three_class"]:
            adapter = get_adapter_for_dataset(dataset.dataset_type)
            df, _ = adapter.apply_label_strategy(df, req.target_column, req.label_strategy)

        # Generate unique filename for serialized pipeline
        safe_model_filename = f"model_{uuid.uuid4().hex[:12]}.joblib"
        save_path = str(settings.SAVED_MODELS_DIR / safe_model_filename)

        trainer = ModelTrainingPipeline(
            algorithm=req.algorithm,
            hyperparameters=req.hyperparameters.model_dump(),
            imbalance_strategy=req.imbalance_strategy,
            test_size=req.test_size,
            random_state=req.random_state
        )

        try:
            results = trainer.train_and_evaluate(
                df=df,
                feature_cols=req.feature_columns,
                target_col=req.target_column,
                save_path=save_path
            )
        except Exception as e:
            if os.path.exists(save_path):
                os.remove(save_path)
            raise HTTPException(status_code=500, detail=f"Model training failed: {str(e)}")

        eval_data = results["evaluation"]
        feat_importance = results["feature_importance"]

        model_record = TrainedModelRecord(
            name=req.name.strip() or f"{req.algorithm} - {dataset.name}",
            algorithm=req.algorithm,
            dataset_id=dataset.id,
            dataset_name=dataset.name,
            target_column=req.target_column,
            feature_columns=json.dumps(req.feature_columns),
            classes=json.dumps(eval_data["classes"]),
            hyperparameters=json.dumps(req.hyperparameters.model_dump()),
            imbalance_strategy=req.imbalance_strategy,
            test_size=req.test_size,
            accuracy=eval_data["accuracy"],
            precision_macro=eval_data["precision_macro"],
            recall_macro=eval_data["recall_macro"],
            f1_macro=eval_data["f1_macro"],
            metrics=json.dumps(eval_data),
            feature_importance=json.dumps(feat_importance),
            model_path=save_path
        )

        db.add(model_record)
        db.commit()
        db.refresh(model_record)
        return model_record

    @staticmethod
    def get_input_schema(db: Session, model_id: int) -> Dict[str, Any]:
        record = ModelService.get_by_id(db, model_id)
        dataset = db.query(DatasetRecord).filter(DatasetRecord.id == record.dataset_id).first()
        
        feature_cols = record.get_feature_columns()
        columns_meta = dataset.get_columns_meta() if dataset else {}
        
        # Build schema for frontend form
        schema_items = []
        for col in feature_cols:
            meta = columns_meta.get(col, {})
            data_type = meta.get("data_type", "numeric")
            sample_values = meta.get("sample_values", [])
            
            item = {
                "name": col,
                "label": col.replace("_", " ").title(),
                "data_type": data_type,
                "options": sample_values if data_type == "categorical" else None,
                "default_value": sample_values[0] if (data_type == "categorical" and sample_values) else 0,
                "min_value": None,
                "max_value": None,
                "description": meta.get("name", col)
            }
            schema_items.append(item)

        return {
            "model_id": record.id,
            "model_name": record.name,
            "algorithm": record.algorithm,
            "classes": record.get_classes(),
            "features": schema_items
        }

    @staticmethod
    def compare_models(db: Session) -> Dict[str, Any]:
        models = db.query(TrainedModelRecord).order_by(TrainedModelRecord.f1_macro.desc()).all()
        model_list = []
        comparison_table = []

        for m in models:
            metrics = m.get_metrics()
            item = {
                "id": m.id,
                "name": m.name,
                "algorithm": m.algorithm,
                "dataset_name": m.dataset_name,
                "imbalance_strategy": m.imbalance_strategy,
                "accuracy": m.accuracy,
                "precision_macro": m.precision_macro,
                "recall_macro": m.recall_macro,
                "f1_macro": m.f1_macro,
                "cv_mean_accuracy": metrics.get("cv_mean_accuracy"),
                "roc_auc": metrics.get("roc_auc"),
                "classes": m.get_classes(),
                "created_at": m.created_at.isoformat()
            }
            model_list.append(item)
            
            comparison_table.append({
                "model_name": m.name,
                "algorithm": m.algorithm,
                "Accuracy (%)": round(m.accuracy * 100, 2),
                "Precision (%)": round(m.precision_macro * 100, 2),
                "Recall (%)": round(m.recall_macro * 100, 2),
                "F1-Score (%)": round(m.f1_macro * 100, 2),
                "ROC-AUC": metrics.get("roc_auc", "N/A"),
                "CV Accuracy": metrics.get("cv_mean_accuracy", "N/A")
            })

        return {
            "models": model_list,
            "metrics_comparison": comparison_table
        }
