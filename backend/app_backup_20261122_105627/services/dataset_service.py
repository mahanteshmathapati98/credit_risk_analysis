import os
import json
import shutil
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException

from ..core.config import settings
from ..models.entities import DatasetRecord
from ..ml.adapters import get_adapter_for_dataset, GermanCreditAdapter, HomeCreditAdapter

class DatasetService:

    @staticmethod
    def get_all(db: Session) -> List[DatasetRecord]:
        return db.query(DatasetRecord).order_by(DatasetRecord.created_at.desc()).all()

    @staticmethod
    def get_by_id(db: Session, dataset_id: int) -> DatasetRecord:
        record = db.query(DatasetRecord).filter(DatasetRecord.id == dataset_id).first()
        if not record:
            raise HTTPException(status_code=404, detail=f"Dataset with ID {dataset_id} not found.")
        return record

    @staticmethod
    def preview(db: Session, dataset_id: int, limit: int = 15) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        if not os.path.exists(record.file_path):
            raise HTTPException(status_code=404, detail="Dataset file missing on disk.")
        
        df = pd.read_csv(record.file_path)
        preview_data = df.head(limit).replace({np.nan: None}).to_dict(orient="records")
        
        return {
            "dataset_id": record.id,
            "name": record.name,
            "total_rows": len(df),
            "columns": df.columns.tolist(),
            "preview_rows": preview_data
        }

    @staticmethod
    def get_statistics(db: Session, dataset_id: int) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        if not os.path.exists(record.file_path):
            raise HTTPException(status_code=404, detail="Dataset file missing on disk.")
        
        df = pd.read_csv(record.file_path)
        adapter = get_adapter_for_dataset(record.dataset_type)
        inspected = adapter.inspect(df)
        
        # Numeric descriptive statistics
        num_cols = inspected["numeric_columns"]
        stats_dict = {}
        if num_cols:
            describe_df = df[num_cols].describe().round(2).replace({np.nan: None})
            stats_dict = describe_df.to_dict()

        duplicates_count = int(df.duplicated().sum())

        return {
            "dataset_id": record.id,
            "name": record.name,
            "row_count": len(df),
            "column_count": len(df.columns),
            "duplicates_count": duplicates_count,
            "columns_metadata": inspected["columns"],
            "numeric_statistics": stats_dict,
            "class_distribution": record.get_class_distribution()
        }

    @staticmethod
    def upload(db: Session, file: UploadFile, name: str, dataset_type: str = "custom_csv") -> DatasetRecord:
        # Validate filename and extension
        if not file.filename.lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only CSV files (.csv) are accepted.")

        safe_filename = f"{os.urandom(6).hex()}_{file.filename}"
        dest_path = settings.DATASETS_DIR / safe_filename

        try:
            with open(dest_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

        try:
            df = pd.read_csv(dest_path)
        except Exception as e:
            if os.path.exists(dest_path):
                os.remove(dest_path)
            raise HTTPException(status_code=400, detail=f"Could not parse valid CSV: {str(e)}")

        if len(df) < 10:
            if os.path.exists(dest_path):
                os.remove(dest_path)
            raise HTTPException(status_code=400, detail="Dataset must have at least 10 rows for machine learning.")

        adapter = get_adapter_for_dataset(dataset_type)
        inspected = adapter.inspect(df)

        # Detect candidate target column
        candidate_target = None
        for col in ["credit_risk", "risk_rating", "risk_category", "TARGET", "target", "class", "default"]:
            if col in df.columns:
                candidate_target = col
                break
        if not candidate_target:
            candidates = [col for col, meta in inspected["columns"].items() if meta["is_target_candidate"]]
            if candidates:
                candidate_target = candidates[-1]

        class_dist = {}
        if candidate_target:
            class_dist = df[candidate_target].value_counts().to_dict()
            class_dist = {str(k): int(v) for k, v in class_dist.items()}

        record = DatasetRecord(
            name=name.strip() or file.filename,
            filename=file.filename,
            file_path=str(dest_path),
            dataset_type=dataset_type,
            row_count=len(df),
            column_count=len(df.columns),
            target_column=candidate_target,
            columns_metadata=json.dumps(inspected["columns"]),
            class_distribution=json.dumps(class_dist),
            is_preloaded=False
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def clean(db: Session, dataset_id: int, handle_missing: str, remove_duplicates: bool) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        df = pd.read_csv(record.file_path)
        initial_rows = len(df)

        if remove_duplicates:
            df = df.drop_duplicates()

        duplicates_removed = initial_rows - len(df)

        missing_treated = 0
        if handle_missing == "drop":
            before = len(df)
            df = df.dropna()
            missing_treated = before - len(df)
        elif handle_missing == "impute":
            num_cols = df.select_dtypes(include=[np.number]).columns
            cat_cols = df.select_dtypes(exclude=[np.number]).columns
            for col in num_cols:
                if df[col].isna().sum() > 0:
                    missing_treated += int(df[col].isna().sum())
                    df[col] = df[col].fillna(df[col].median())
            for col in cat_cols:
                if df[col].isna().sum() > 0:
                    missing_treated += int(df[col].isna().sum())
                    df[col] = df[col].fillna("Unknown")

        # Save cleaned dataset
        df.to_csv(record.file_path, index=False)

        adapter = get_adapter_for_dataset(record.dataset_type)
        inspected = adapter.inspect(df)
        
        record.row_count = len(df)
        record.column_count = len(df.columns)
        record.columns_metadata = json.dumps(inspected["columns"])
        db.commit()

        return {
            "dataset_id": record.id,
            "initial_rows": initial_rows,
            "final_rows": len(df),
            "duplicates_removed": duplicates_removed,
            "missing_values_treated": missing_treated
        }

    @staticmethod
    def map_labels(db: Session, dataset_id: int, target_col: str, strategy: str, custom_mapping: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        df = pd.read_csv(record.file_path)

        if target_col not in df.columns:
            raise HTTPException(status_code=400, detail=f"Column '{target_col}' does not exist in dataset.")

        adapter = get_adapter_for_dataset(record.dataset_type)
        if record.dataset_type == "custom_csv":
            df_processed, info = adapter.apply_label_strategy(df, target_col, strategy, custom_mapping)
        else:
            df_processed, info = adapter.apply_label_strategy(df, target_col, strategy)

        # Update dataset file with mapped target
        df_processed.to_csv(record.file_path, index=False)

        inspected = adapter.inspect(df_processed)
        record.target_column = target_col
        record.class_distribution = json.dumps(info["class_distribution"])
        record.columns_metadata = json.dumps(inspected["columns"])
        db.commit()

        return info
