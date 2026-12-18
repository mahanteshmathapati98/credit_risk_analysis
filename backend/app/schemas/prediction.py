from typing import Any, Optional, Dict, List
from pydantic import BaseModel, ConfigDict
import datetime

class PredictRequest(BaseModel):
    model_id: int
    applicant_name: Optional[str] = "Applicant"
    features: Dict[str, Any]

class KeyFactor(BaseModel):
    feature: str
    label: str
    value: Any
    impact: str  # increases_risk, reduces_risk, neutral
    importance_rank: int
    description: Optional[str] = None

class PredictResponse(BaseModel):
    reference_id: str
    applicant_name: str
    model_id: int
    model_name: str
    predicted_class: str
    confidence: float
    probabilities: Dict[str, float]
    key_factors: List[KeyFactor]
    created_at: datetime.datetime

class PredictionItem(BaseModel):
    id: int
    reference_id: str
    applicant_name: str
    model_id: int
    model_name: str
    predicted_class: str
    confidence: float
    probabilities: Dict[str, float]
    key_factors: List[KeyFactor]
    applicant_data: Dict[str, Any]
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class ModelFeatureSchemaItem(BaseModel):
    name: str
    label: str
    data_type: str  # "numeric" or "categorical"
    default_value: Any
    options: Optional[List[str]] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    description: Optional[str] = None

class ModelInputSchemaResponse(BaseModel):
    model_id: int
    model_name: str
    algorithm: str
    classes: List[str]
    features: List[ModelFeatureSchemaItem]
