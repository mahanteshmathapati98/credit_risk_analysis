import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ColumnMeta(BaseModel):
    name: str
    data_type: str
    non_null_count: int
    null_count: int
    null_percentage: float
    unique_count: int
    sample_values: List[Any] = Field(default_factory=list)
    is_target_candidate: bool


class DatasetSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    filename: str
    dataset_type: str
    row_count: int
    column_count: int
    target_column: Optional[str] = None
    is_preloaded: bool
    created_at: datetime.datetime


class DatasetDetail(DatasetSummary):
    columns_metadata: Dict[str, ColumnMeta] = Field(default_factory=dict)
    class_distribution: Dict[str, int] = Field(default_factory=dict)
    preview_rows: List[Dict[str, Any]] = Field(default_factory=list)


class CleanDatasetRequest(BaseModel):
    handle_missing: Literal["drop", "impute", "none"] = "impute"
    remove_duplicates: bool = True


class LabelMappingRequest(BaseModel):
    target_column: str = Field(min_length=1, max_length=128)
    strategy: Literal["binary", "three_class", "custom", "keep"] = "three_class"
    mapping: Optional[Dict[str, str]] = None
    notes: Optional[str] = Field(default=None, max_length=500)
