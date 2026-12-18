from typing import Any, Optional, Dict, List
from pydantic import BaseModel

class DashboardStatsResponse(BaseModel):
    total_datasets: int
    total_records: int
    total_models: int
    total_predictions: int
    
    # Risk Distribution
    low_risk_count: int
    medium_risk_count: int
    high_risk_count: int
    risk_distribution_percentages: Dict[str, float]
    
    # Best Model Performance
    best_model_name: Optional[str] = None
    best_model_algorithm: Optional[str] = None
    best_accuracy: float = 0.0
    best_precision: float = 0.0
    best_recall: float = 0.0
    best_f1: float = 0.0
    
    # Chart Data
    risk_pie_chart: List[Dict[str, Any]]
    model_comparison_bar_chart: List[Dict[str, Any]]
    recent_predictions: List[Dict[str, Any]]
    top_features_aggregate: List[Dict[str, Any]]
