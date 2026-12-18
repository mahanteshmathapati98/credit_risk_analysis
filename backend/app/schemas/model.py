import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class HyperparametersConfig(BaseModel):
    n_estimators: int = Field(default=100, ge=10, le=1000)
    max_depth: Optional[int] = Field(default=10, ge=1, le=100)
    min_samples_split: int = Field(default=2, ge=2, le=100)
    learning_rate: Optional[float] = Field(default=0.1, gt=0, le=1)
    subsample: Optional[float] = Field(default=1.0, gt=0, le=1)


class TrainModelRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    algorithm: Literal["Random Forest", "Gradient Boosting"]
    dataset_id: int = Field(gt=0)
    target_column: str = Field(min_length=1, max_length=128)
    feature_columns: List[str] = Field(min_length=1)
    label_strategy: Literal["keep", "binary", "three_class"] = "keep"
    imbalance_strategy: Literal["none", "class_weight", "smote"] = "none"
    test_size: float = Field(default=0.2, gt=0.05, lt=0.5)
    random_state: int = Field(default=42, ge=0)
    hyperparameters: HyperparametersConfig = Field(default_factory=HyperparametersConfig)

    @model_validator(mode="after")
    def validate_feature_selection(self):
        if len(self.feature_columns) != len(set(self.feature_columns)):
            raise ValueError("Feature columns must not contain duplicates.")
        if self.target_column in self.feature_columns:
            raise ValueError("The target column cannot also be selected as a feature.")
        if any(not column or not column.strip() for column in self.feature_columns):
            raise ValueError("Feature column names cannot be empty.")
        return self


class MetricBreakdown(BaseModel):
    precision: float
    recall: float
    f1_score: float
    support: int


class ModelEvaluationData(BaseModel):
    accuracy: float
    precision_macro: float
    recall_macro: float
    f1_macro: float
    precision_weighted: float
    recall_weighted: float
    f1_weighted: float
    confusion_matrix: List[List[int]]
    classes: List[str]
    per_class_metrics: Dict[str, MetricBreakdown]
    classification_report_raw: str
    roc_auc: Optional[float] = None
    roc_curve: Optional[Dict[str, Any]] = None
    cv_mean_accuracy: Optional[float] = None
    cv_std_accuracy: Optional[float] = None
    cv_n_splits: Optional[int] = None
    imbalance_summary: Dict[str, Any]


class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float
    percentage: float
    rank: int
    description: Optional[str] = None


class ModelSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    algorithm: str
    dataset_id: int
    dataset_name: str
    target_column: str
    classes: List[str]
    imbalance_strategy: str
    test_size: float
    accuracy: float
    precision_macro: float
    recall_macro: float
    f1_macro: float
    created_at: datetime.datetime


class ModelDetail(ModelSummary):
    feature_columns: List[str]
    hyperparameters: Dict[str, Any]
    metrics: ModelEvaluationData
    feature_importance: List[FeatureImportanceItem]


class CompareModelsResponse(BaseModel):
    models: List[Dict[str, Any]]
    metrics_comparison: List[Dict[str, Any]]
