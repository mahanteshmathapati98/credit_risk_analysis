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

        try:
            df = pd.read_csv(dataset.file_path)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, OSError) as exc:
            raise HTTPException(status_code=400, detail=f"Dataset CSV could not be read: {exc}") from exc

        # Treat non-finite numeric values as missing so imputers can handle them.
        df = df.replace([np.inf, -np.inf], np.nan)

        # Validate target column
        if req.target_column not in df.columns:
            raise HTTPException(status_code=400, detail=f"Target column '{req.target_column}' not found in dataset.")

        # Validate feature columns
        missing_features = [col for col in req.feature_columns if col not in df.columns]
        if missing_features:
            raise HTTPException(status_code=400, detail=f"Features not found in dataset: {', '.join(missing_features)}")

        if len(req.feature_columns) == 0:
            raise HTTPException(status_code=400, detail="At least one feature column must be selected.")
        if req.target_column in req.feature_columns:
            raise HTTPException(status_code=400, detail="The target column must not be included among model features.")
        if len(req.feature_columns) != len(set(req.feature_columns)):
            raise HTTPException(status_code=400, detail="Feature selection contains duplicate columns.")

        identifier_columns = {
            "id", "sk_id_curr", "applicant_id", "customer_id", "record_id", "row_id"
        }
        selected_identifiers = [
            col for col in req.feature_columns if col.strip().lower() in identifier_columns
        ]
        if selected_identifiers:
            raise HTTPException(
                status_code=400,
                detail="Identifier columns should not be used as predictive features: " + ", ".join(selected_identifiers),
            )

        if df[req.target_column].isna().any():
            missing_targets = int(df[req.target_column].isna().sum())
            raise HTTPException(
                status_code=400,
                detail=f"Target column contains {missing_targets} missing labels. Clean the target column before training.",
            )
        class_counts = df[req.target_column].value_counts(dropna=True)
        if len(class_counts) < 2:
            raise HTTPException(status_code=400, detail="Classification requires at least two target classes.")
        if int(class_counts.min()) < 2:
            raise HTTPException(
                status_code=400,
                detail="Each target class must contain at least two rows for a stratified train/test split.",
            )
        test_rows = int(np.ceil(len(df) * req.test_size))
        train_rows = len(df) - test_rows
        if test_rows < len(class_counts) or train_rows < len(class_counts):
            raise HTTPException(
                status_code=400,
                detail="The dataset is too small for the selected test split and number of classes.",
            )

        empty_features = [col for col in req.feature_columns if df[col].isna().all()]
        if empty_features:
            raise HTTPException(
                status_code=400,
                detail="Selected features contain only missing values: " + ", ".join(empty_features),
            )

        # Apply project-defined label strategy in-memory; the source CSV is not overwritten.
        if req.label_strategy in ["binary", "three_class"]:
            adapter = get_adapter_for_dataset(dataset.dataset_type)
            try:
                df, _ = adapter.apply_label_strategy(df, req.target_column, req.label_strategy)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            remapped_counts = df[req.target_column].value_counts(dropna=True)
            remapped_test_rows = int(np.ceil(len(df) * req.test_size))
            remapped_train_rows = len(df) - remapped_test_rows
            if (
                len(remapped_counts) < 2
                or int(remapped_counts.min()) < 2
                or remapped_test_rows < len(remapped_counts)
                or remapped_train_rows < len(remapped_counts)
            ):
                raise HTTPException(
                    status_code=400,
                    detail="The selected label strategy does not leave enough rows in each class for the chosen stratified train/test split.",
                )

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
        try:
            db.commit()
            db.refresh(model_record)
        except Exception as exc:
            db.rollback()
            if os.path.exists(save_path):
                os.remove(save_path)
            raise HTTPException(status_code=500, detail="The model was trained but could not be registered in the database.") from exc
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
        # Fetch all saved training records, newest first
        models = (
            db.query(TrainedModelRecord)
            .order_by(TrainedModelRecord.created_at.desc())
            .all()
        )

        latest_models = {}
        
        # Keep only the latest run for each dataset + algorithm
        for m in models:
            key = (m.dataset_name, m.algorithm)

            if key not in latest_models:
                latest_models[key] = m

        model_list = []
        comparison_table = []

        for m in latest_models.values():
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
                "cv_n_splits": metrics.get("cv_n_splits"),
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
                "CV Accuracy": metrics.get("cv_mean_accuracy", "N/A"),
                "CV Folds": metrics.get("cv_n_splits", "N/A")
            })

        return {
            "models": model_list,
            "metrics_comparison": comparison_table
        }
