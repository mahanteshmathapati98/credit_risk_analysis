from typing import Any, Optional, Dict, List
from pydantic import BaseModel
import datetime

class HyperparametersConfig(BaseModel):
    n_estimators: int = 100
    max_depth: Optional[int] = 10
    min_samples_split: int = 2
    learning_rate: Optional[float] = 0.1  # For Gradient Boosting
    subsample: Optional[float] = 1.0     # For Gradient Boosting

class TrainModelRequest(BaseModel):
    name: str
    algorithm: str  # "Random Forest" or "Gradient Boosting"
    dataset_id: int
    target_column: str
    feature_columns: List[str]
    label_strategy: str = "keep"  # "keep", "binary", "three_class"
    imbalance_strategy: str = "none"  # "none", "class_weight", "smote"
    test_size: float = 0.2
    random_state: int = 42
    hyperparameters: HyperparametersConfig = HyperparametersConfig()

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
    imbalance_summary: Dict[str, Any]

class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float
    percentage: float
    rank: int
    description: Optional[str] = None

class ModelSummary(BaseModel):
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

    class Config:
        from_attributes = True

class ModelDetail(ModelSummary):
    feature_columns: List[str]
    hyperparameters: Dict[str, Any]
    metrics: ModelEvaluationData
    feature_importance: List[FeatureImportanceItem]

class CompareModelsResponse(BaseModel):
    models: List[Dict[str, Any]]
    metrics_comparison: List[Dict[str, Any]]
