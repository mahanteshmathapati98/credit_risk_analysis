from __future__ import annotations

import csv
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..core.config import settings
from ..ml.adapters import get_adapter_for_dataset
from ..models.entities import DatasetRecord


class DatasetService:
    MIN_ROWS = 10
    UPLOAD_CHUNK_SIZE = 1024 * 1024
    ALLOWED_DATASET_TYPES = {"custom_csv", "german_credit", "home_credit"}

    @staticmethod
    def _read_dataset(record: DatasetRecord) -> pd.DataFrame:
        path = Path(record.file_path)
        if not path.is_file():
            raise HTTPException(status_code=404, detail="Dataset file is missing from storage.")
        try:
            return pd.read_csv(path)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, OSError) as exc:
            raise HTTPException(status_code=400, detail=f"Dataset CSV could not be read: {exc}") from exc

    @staticmethod
    def _distribution(series: Optional[pd.Series]) -> Dict[str, int]:
        if series is None:
            return {}
        counts = series.value_counts(dropna=True).to_dict()
        return {str(key): int(value) for key, value in counts.items()}

    @staticmethod
    def _atomic_csv_replace(df: pd.DataFrame, destination: Path) -> Path:
        """Write a CSV beside its destination and atomically replace the destination."""
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{destination.stem}_", suffix=".tmp", dir=str(destination.parent)
        )
        os.close(fd)
        temp_path = Path(temp_name)
        try:
            df.to_csv(temp_path, index=False)
            os.replace(temp_path, destination)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise
        return destination

    @staticmethod
    def _replace_file_and_commit(
        df: pd.DataFrame,
        record: DatasetRecord,
        db: Session,
        metadata: Dict[str, Any],
    ) -> None:
        """Replace a dataset file and commit metadata, restoring the old file on DB failure."""
        destination = Path(record.file_path)
        if not destination.is_file():
            raise HTTPException(status_code=404, detail="Dataset file is missing from storage.")

        fd, temp_name = tempfile.mkstemp(
            prefix=f".{destination.stem}_", suffix=".tmp", dir=str(destination.parent)
        )
        os.close(fd)
        temp_path = Path(temp_name)
        backup_path = Path(f"{temp_name}.backup")

        try:
            df.to_csv(temp_path, index=False)
            shutil.copy2(destination, backup_path)
            os.replace(temp_path, destination)

            for field, value in metadata.items():
                setattr(record, field, value)
            db.commit()
        except Exception as exc:
            db.rollback()
            if backup_path.exists():
                os.replace(backup_path, destination)
            raise HTTPException(status_code=500, detail="Could not safely save dataset changes. The original CSV was restored.") from exc
        finally:
            temp_path.unlink(missing_ok=True)
            backup_path.unlink(missing_ok=True)

    @staticmethod
    def get_all(db: Session) -> List[DatasetRecord]:
        return db.query(DatasetRecord).order_by(DatasetRecord.created_at.desc()).all()

    @staticmethod
    def get_by_id(db: Session, dataset_id: int) -> DatasetRecord:
        record = db.query(DatasetRecord).filter(DatasetRecord.id == dataset_id).first()
        if not record:
            raise HTTPException(status_code=404, detail=f"Dataset with ID {dataset_id} was not found.")
        return record

    @staticmethod
    def preview(db: Session, dataset_id: int, limit: int = 15) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        df = DatasetService._read_dataset(record)
        preview_data = df.head(limit).replace({np.nan: None}).to_dict(orient="records")
        return {
            "dataset_id": record.id,
            "name": record.name,
            "total_rows": len(df),
            "columns": df.columns.tolist(),
            "preview_rows": preview_data,
        }

    @staticmethod
    def get_statistics(db: Session, dataset_id: int) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        df = DatasetService._read_dataset(record)
        inspected = get_adapter_for_dataset(record.dataset_type).inspect(df)

        numeric_statistics: Dict[str, Any] = {}
        numeric_columns = inspected["numeric_columns"]
        if numeric_columns:
            describe = df[numeric_columns].describe().round(2).replace({np.nan: None})
            numeric_statistics = describe.to_dict()

        target_distribution = {}
        if record.target_column and record.target_column in df.columns:
            target_distribution = DatasetService._distribution(df[record.target_column])

        total_missing = int(df.isna().sum().sum())
        missing_by_column = {str(col): int(count) for col, count in df.isna().sum().items() if count > 0}

        return {
            "dataset_id": record.id,
            "name": record.name,
            "row_count": len(df),
            "column_count": len(df.columns),
            "duplicates_count": int(df.duplicated().sum()),
            "missing_values_count": total_missing,
            "missing_values_by_column": missing_by_column,
            "columns_metadata": inspected["columns"],
            "numeric_statistics": numeric_statistics,
            "class_distribution": target_distribution,
        }

    @staticmethod
    def upload(db: Session, file: UploadFile, name: str, dataset_type: str = "custom_csv") -> DatasetRecord:
        original_filename = (file.filename or "").replace("\\", "/").split("/")[-1].strip()
        if not original_filename:
            raise HTTPException(status_code=400, detail="A filename is required.")
        if Path(original_filename).suffix.lower() not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Only CSV files (.csv) are accepted.")
        if dataset_type not in DatasetService.ALLOWED_DATASET_TYPES:
            raise HTTPException(status_code=400, detail="Unsupported dataset type.")

        safe_original = re.sub(r"[^A-Za-z0-9._-]+", "_", original_filename).strip("._") or "dataset.csv"
        if not safe_original.lower().endswith(".csv"):
            safe_original += ".csv"
        safe_filename = f"{os.urandom(8).hex()}_{safe_original}"[:240]
        destination = Path(settings.DATASETS_DIR) / safe_filename
        max_bytes = int(settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024
        total_bytes = 0

        try:
            with destination.open("wb") as output:
                while True:
                    chunk = file.file.read(DatasetService.UPLOAD_CHUNK_SIZE)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise HTTPException(
                            status_code=413,
                            detail=f"CSV exceeds the {settings.MAX_UPLOAD_SIZE_MB} MB upload limit.",
                        )
                    output.write(chunk)

            try:
                with destination.open("r", encoding="utf-8-sig", newline="") as csv_file:
                    header = next(csv.reader(csv_file), [])
                normalised_header = [str(column).strip() for column in header]
                if len(normalised_header) != len(set(normalised_header)):
                    raise HTTPException(status_code=400, detail="CSV contains duplicate column names. Rename them and upload again.")
                if any(not column for column in normalised_header):
                    raise HTTPException(status_code=400, detail="CSV contains an empty column name.")
                df = pd.read_csv(destination)
            except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, OSError, StopIteration, csv.Error) as exc:
                raise HTTPException(status_code=400, detail=f"Could not parse a valid CSV file: {exc}") from exc

            if df.empty or len(df) < DatasetService.MIN_ROWS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Dataset must contain at least {DatasetService.MIN_ROWS} data rows.",
                )
            if len(df.columns) < 2:
                raise HTTPException(status_code=400, detail="CSV must contain at least one feature column and one target column.")
            if not df.columns.is_unique:
                raise HTTPException(status_code=400, detail="CSV contains duplicate column names. Rename them and upload again.")
            if any(not str(column).strip() for column in df.columns):
                raise HTTPException(status_code=400, detail="CSV contains an empty column name.")

            adapter = get_adapter_for_dataset(dataset_type)
            inspected = adapter.inspect(df)

            target_column = None
            for candidate in ["credit_risk", "risk_rating", "risk_category", "TARGET", "target", "class", "default"]:
                if candidate in df.columns:
                    target_column = candidate
                    break
            if target_column is None:
                candidates = [
                    column for column, meta in inspected["columns"].items()
                    if meta["is_target_candidate"]
                ]
                if candidates:
                    target_column = candidates[-1]

            class_distribution = DatasetService._distribution(df[target_column]) if target_column else {}
            display_name = (name or original_filename).strip()[:128] or original_filename[:128]
            record = DatasetRecord(
                name=display_name,
                filename=safe_original[:256],
                file_path=str(destination),
                dataset_type=dataset_type,
                row_count=len(df),
                column_count=len(df.columns),
                target_column=target_column,
                columns_metadata=json.dumps(inspected["columns"], ensure_ascii=False),
                class_distribution=json.dumps(class_distribution, ensure_ascii=False),
                is_preloaded=False,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except HTTPException:
            db.rollback()
            destination.unlink(missing_ok=True)
            raise
        except Exception as exc:
            db.rollback()
            destination.unlink(missing_ok=True)
            raise HTTPException(status_code=500, detail="Dataset upload failed. Check the CSV and try again.") from exc
        finally:
            try:
                file.file.close()
            except Exception:
                pass

    @staticmethod
    def clean(db: Session, dataset_id: int, handle_missing: str, remove_duplicates: bool) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        df = DatasetService._read_dataset(record)
        initial_rows = len(df)
        initial_missing = int(df.isna().sum().sum())

        if remove_duplicates:
            df = df.drop_duplicates().reset_index(drop=True)
        duplicates_removed = initial_rows - len(df)

        rows_removed_for_missing = 0
        target_rows_removed = 0
        if handle_missing == "drop":
            before = len(df)
            df = df.dropna().reset_index(drop=True)
            rows_removed_for_missing = before - len(df)
        elif handle_missing == "impute":
            # Feature values can be imputed; target labels are ground truth and
            # must never be invented. Rows without a target are removed instead.
            target_rows_removed = 0
            if record.target_column and record.target_column in df.columns:
                target_rows_removed = int(df[record.target_column].isna().sum())
                if target_rows_removed:
                    df = df.dropna(subset=[record.target_column]).reset_index(drop=True)
            feature_columns = [
                column for column in df.columns
                if column != record.target_column
            ]
            numeric_columns = [
                column for column in df[feature_columns].select_dtypes(include=[np.number]).columns
            ]
            categorical_columns = [
                column for column in df[feature_columns].select_dtypes(exclude=[np.number]).columns
            ]
            for column in numeric_columns:
                if df[column].isna().any():
                    median = df[column].median()
                    fill_value = median if pd.notna(median) else 0
                    df[column] = df[column].fillna(fill_value)
            for column in categorical_columns:
                if df[column].isna().any():
                    df[column] = df[column].fillna("Unknown")
        elif handle_missing != "none":
            raise HTTPException(status_code=422, detail="handle_missing must be 'drop', 'impute', or 'none'.")

        if len(df) < DatasetService.MIN_ROWS:
            raise HTTPException(
                status_code=400,
                detail=f"Cleaning would leave fewer than {DatasetService.MIN_ROWS} rows. No changes were saved.",
            )

        adapter = get_adapter_for_dataset(record.dataset_type)
        inspected = adapter.inspect(df)
        class_distribution = (
            DatasetService._distribution(df[record.target_column])
            if record.target_column and record.target_column in df.columns else {}
        )
        metadata = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns_metadata": json.dumps(inspected["columns"], ensure_ascii=False),
            "class_distribution": json.dumps(class_distribution, ensure_ascii=False),
        }
        DatasetService._replace_file_and_commit(df, record, db, metadata)

        return {
            "dataset_id": record.id,
            "initial_rows": initial_rows,
            "final_rows": len(df),
            "duplicates_removed": duplicates_removed,
            "missing_values_before": initial_missing,
            "missing_values_after": int(df.isna().sum().sum()),
            "rows_removed_for_missing": rows_removed_for_missing,
            "target_rows_removed": target_rows_removed,
            "missing_values_treated": initial_missing - int(df.isna().sum().sum()),
            "class_distribution": class_distribution,
        }

    @staticmethod
    def map_labels(
        db: Session,
        dataset_id: int,
        target_col: str,
        strategy: str,
        custom_mapping: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        record = DatasetService.get_by_id(db, dataset_id)
        df = DatasetService._read_dataset(record)

        if target_col not in df.columns:
            raise HTTPException(status_code=400, detail=f"Column '{target_col}' does not exist in this dataset.")
        if df[target_col].dropna().empty:
            raise HTTPException(status_code=400, detail="The selected target column contains no non-empty labels.")
        if strategy not in {"keep", "binary", "three_class", "custom"}:
            raise HTTPException(status_code=422, detail="Unsupported label mapping strategy.")

        adapter = get_adapter_for_dataset(record.dataset_type)
        try:
            processed, info = adapter.apply_label_strategy(df, target_col, strategy, custom_mapping)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        inspected = adapter.inspect(processed)
        class_distribution = DatasetService._distribution(processed[target_col])
        metadata = {
            "target_column": target_col,
            "class_distribution": json.dumps(class_distribution, ensure_ascii=False),
            "columns_metadata": json.dumps(inspected["columns"], ensure_ascii=False),
        }
        # Keep is deliberately a metadata refresh only; no CSV rewrite is needed.
        if strategy != "keep":
            DatasetService._replace_file_and_commit(processed, record, db, metadata)
        else:
            for field, value in metadata.items():
                setattr(record, field, value)
            db.commit()

        info["class_distribution"] = class_distribution
        return info
