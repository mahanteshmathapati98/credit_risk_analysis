from typing import Any, Optional, Dict, List
from pydantic import BaseModel
import datetime

class ColumnMeta(BaseModel):
    name: str
    data_type: str  # numeric, categorical, datetime, other
    non_null_count: int
    null_count: int
    null_percentage: float
    unique_count: int
    sample_values: List[Any]
    is_target_candidate: bool

class DatasetSummary(BaseModel):
    id: int
    name: str
    filename: str
    dataset_type: str
    row_count: int
    column_count: int
    target_column: Optional[str] = None
    is_preloaded: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class DatasetDetail(DatasetSummary):
    columns_metadata: Dict[str, ColumnMeta]
    class_distribution: Dict[str, int]
    preview_rows: List[Dict[str, Any]] = []

class CleanDatasetRequest(BaseModel):
    handle_missing: str = "impute"  # "drop", "impute", "none"
    remove_duplicates: bool = True

class LabelMappingRequest(BaseModel):
    target_column: str
    strategy: str  # "binary", "three_class", "custom"
    mapping: Optional[Dict[str, str]] = None  # e.g. {"1": "Low Risk", "2": "High Risk"}
    notes: Optional[str] = None
