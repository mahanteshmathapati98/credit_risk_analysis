import datetime
import json
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from ..database.session import Base

class DatasetRecord(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    filename = Column(String(256), nullable=False)
    file_path = Column(String(512), nullable=False)
    dataset_type = Column(String(64), default="custom_csv")  # german_credit, home_credit, custom_csv
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    target_column = Column(String(128), nullable=True)
    columns_metadata = Column(Text, default="{}")  # JSON string of column types, null counts, distinct count
    class_distribution = Column(Text, default="{}")  # JSON string of class counts
    is_preloaded = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))

    # Relationships
    models = relationship("TrainedModelRecord", back_populates="dataset", cascade="all, delete-orphan")

    def get_columns_meta(self):
        try:
            return json.loads(self.columns_metadata)
        except Exception:
            return {}

    def get_class_distribution(self):
        try:
            return json.loads(self.class_distribution)
        except Exception:
            return {}


class TrainedModelRecord(Base):
    __tablename__ = "trained_models"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    algorithm = Column(String(64), nullable=False)  # "Random Forest" or "Gradient Boosting"
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    dataset_name = Column(String(128), default="")
    target_column = Column(String(128), nullable=False)
    feature_columns = Column(Text, default="[]")  # JSON array
    classes = Column(Text, default="[]")  # JSON array of class labels
    hyperparameters = Column(Text, default="{}")  # JSON dict
    imbalance_strategy = Column(String(32), default="none")  # none, class_weight, smote
    test_size = Column(Float, default=0.2)
    
    # Primary Metrics
    accuracy = Column(Float, default=0.0)
    precision_macro = Column(Float, default=0.0)
    recall_macro = Column(Float, default=0.0)
    f1_macro = Column(Float, default=0.0)
    
    # Detailed evaluations
    metrics = Column(Text, default="{}")  # JSON dict with confusion_matrix, per_class, cv_scores, roc_auc
    feature_importance = Column(Text, default="[]")  # JSON array of {feature, importance, rank}
    model_path = Column(String(512), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))

    # Relationships
    dataset = relationship("DatasetRecord", back_populates="models")
    predictions = relationship("PredictionRecord", back_populates="model", cascade="all, delete-orphan")

    def get_feature_columns(self):
        try:
            return json.loads(self.feature_columns)
        except Exception:
            return []

    def get_classes(self):
        try:
            return json.loads(self.classes)
        except Exception:
            return []

    def get_hyperparameters(self):
        try:
            return json.loads(self.hyperparameters)
        except Exception:
            return {}

    def get_metrics(self):
        try:
            return json.loads(self.metrics)
        except Exception:
            return {}

    def get_feature_importance(self):
        try:
            return json.loads(self.feature_importance)
        except Exception:
            return []


class PredictionRecord(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    reference_id = Column(String(64), unique=True, index=True, nullable=False)
    applicant_name = Column(String(128), default="Applicant")
    model_id = Column(Integer, ForeignKey("trained_models.id", ondelete="CASCADE"), nullable=False)
    model_name = Column(String(128), default="")
    applicant_data = Column(Text, default="{}")  # JSON input dictionary
    predicted_class = Column(String(64), nullable=False)
    confidence = Column(Float, default=0.0)
    probabilities = Column(Text, default="{}")  # JSON dict e.g. {"Low Risk": 0.85, ...}
    key_factors = Column(Text, default="[]")  # JSON array of key contributing factors
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))

    # Relationships
    model = relationship("TrainedModelRecord", back_populates="predictions")

    def get_applicant_data(self):
        try:
            return json.loads(self.applicant_data)
        except Exception:
            return {}

    def get_probabilities(self):
        try:
            return json.loads(self.probabilities)
        except Exception:
            return {}

    def get_key_factors(self):
        try:
            return json.loads(self.key_factors)
        except Exception:
            return []
