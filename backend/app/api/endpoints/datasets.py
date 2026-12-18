from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from ...database.session import get_db
from ...services.dataset_service import DatasetService
from ...schemas.dataset import (
    DatasetSummary, DatasetDetail, CleanDatasetRequest, LabelMappingRequest
)

router = APIRouter(prefix="/datasets", tags=["Datasets"])

@router.get("", response_model=List[DatasetSummary])
def list_datasets(db: Session = Depends(get_db)):
    return DatasetService.get_all(db)

@router.post("/upload", response_model=DatasetSummary)
def upload_dataset(
    file: UploadFile = File(...),
    name: Optional[str] = Form(""),
    dataset_type: Optional[str] = Form("custom_csv"),
    db: Session = Depends(get_db)
):
    return DatasetService.upload(db, file, name or file.filename, dataset_type)

@router.get("/{dataset_id}")
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    rec = DatasetService.get_by_id(db, dataset_id)
    return {
        "id": rec.id,
        "name": rec.name,
        "filename": rec.filename,
        "dataset_type": rec.dataset_type,
        "row_count": rec.row_count,
        "column_count": rec.column_count,
        "target_column": rec.target_column,
        "columns_metadata": rec.get_columns_meta(),
        "class_distribution": rec.get_class_distribution(),
        "is_preloaded": rec.is_preloaded,
        "created_at": rec.created_at
    }

@router.get("/{dataset_id}/preview")
def preview_dataset(dataset_id: int, limit: int = Query(15, ge=1, le=100), db: Session = Depends(get_db)):
    return DatasetService.preview(db, dataset_id, limit)

@router.get("/{dataset_id}/statistics")
def get_dataset_statistics(dataset_id: int, db: Session = Depends(get_db)):
    return DatasetService.get_statistics(db, dataset_id)

@router.post("/{dataset_id}/clean")
def clean_dataset(dataset_id: int, req: CleanDatasetRequest, db: Session = Depends(get_db)):
    return DatasetService.clean(db, dataset_id, req.handle_missing, req.remove_duplicates)

@router.post("/{dataset_id}/map-labels")
def map_dataset_labels(dataset_id: int, req: LabelMappingRequest, db: Session = Depends(get_db)):
    return DatasetService.map_labels(db, dataset_id, req.target_column, req.strategy, req.mapping)
