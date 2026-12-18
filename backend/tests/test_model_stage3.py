import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.session import Base
from app.models.entities import DatasetRecord
from app.schemas.model import HyperparametersConfig, TrainModelRequest
from app.services.model_service import ModelService
from app.schemas.prediction import PredictRequest
from app.services.prediction_service import PredictionService


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_model_schema_rejects_target_leakage_and_duplicate_features():
    common = {
        "name": "Test model",
        "algorithm": "Random Forest",
        "dataset_id": 1,
        "target_column": "credit_risk",
    }
    with pytest.raises(ValueError, match="target column"):
        TrainModelRequest(**common, feature_columns=["age", "credit_risk"])
    with pytest.raises(ValueError, match="duplicates"):
        TrainModelRequest(**common, feature_columns=["age", "age"])


def test_home_credit_identifier_feature_is_rejected(db_session, tmp_path, monkeypatch):
    dataset_path = Path(__file__).resolve().parents[1] / "datasets" / "home_credit_sample.csv"
    dataset = DatasetRecord(
        name="Home Credit-like Synthetic Sample", filename=dataset_path.name, file_path=str(dataset_path),
        dataset_type="home_credit", row_count=1000, column_count=13, target_column="TARGET",
        columns_metadata="{}", class_distribution="{}", is_preloaded=True,
    )
    db_session.add(dataset)
    db_session.commit()
    monkeypatch.setattr(settings, "SAVED_MODELS_DIR", tmp_path / "models")
    request = TrainModelRequest(
        name="ID leak test", algorithm="Random Forest", dataset_id=dataset.id,
        target_column="TARGET", feature_columns=["SK_ID_CURR", "AMT_CREDIT"],
    )
    with pytest.raises(HTTPException) as error:
        ModelService.train_model(db_session, request)
    assert error.value.status_code == 400
    assert "Identifier columns" in error.value.detail


def test_random_forest_training_saves_model_and_fold_specific_metrics(db_session, tmp_path, monkeypatch):
    dataset_path = Path(__file__).resolve().parents[1] / "datasets" / "german_credit.csv"
    df = pd.read_csv(dataset_path)
    dataset = DatasetRecord(
        name="German Credit-like Synthetic Sample", filename=dataset_path.name, file_path=str(dataset_path),
        dataset_type="german_credit", row_count=len(df), column_count=len(df.columns),
        target_column="credit_risk", columns_metadata="{}",
        class_distribution=json.dumps({str(k): int(v) for k, v in df["credit_risk"].value_counts().to_dict().items()}),
        is_preloaded=True,
    )
    db_session.add(dataset)
    db_session.commit()
    db_session.refresh(dataset)
    model_dir = tmp_path / "saved_models"
    monkeypatch.setattr(settings, "SAVED_MODELS_DIR", model_dir)

    feature_columns = [column for column in df.columns if column != "credit_risk"]
    request = TrainModelRequest(
        name="Random Forest stage test",
        algorithm="Random Forest",
        dataset_id=dataset.id,
        target_column="credit_risk",
        feature_columns=feature_columns,
        imbalance_strategy="smote",
        test_size=0.2,
        random_state=42,
        hyperparameters=HyperparametersConfig(n_estimators=20, max_depth=8, min_samples_split=2),
    )
    model = ModelService.train_model(db_session, request)

    assert Path(model.model_path).is_file()
    assert 0.0 <= model.accuracy <= 1.0
    assert 0.0 <= model.f1_macro <= 1.0
    assert model.get_metrics().get("cv_mean_accuracy") is not None
    assert model.get_feature_columns() == feature_columns
    importance = model.get_feature_importance()
    assert {item["feature"] for item in importance} == set(feature_columns)
    assert abs(sum(item["percentage"] for item in importance) - 100.0) < 0.2

    first_row = df.iloc[0]
    numeric_columns = set(df[feature_columns].select_dtypes(include=["number"]).columns)
    prediction_features = {
        column: (float(first_row[column]) if column in numeric_columns else str(first_row[column]))
        for column in feature_columns
    }
    prediction = PredictionService.predict(
        db_session,
        PredictRequest(model_id=model.id, applicant_name="Test Applicant", features=prediction_features),
    )
    probabilities = prediction.get_probabilities()
    assert prediction.predicted_class in model.get_classes()
    assert abs(sum(probabilities.values()) - 1.0) < 0.02
    assert prediction.reference_id.startswith("APP-")
    assert db_session.query(__import__("app.models.entities", fromlist=["PredictionRecord"]).PredictionRecord).count() == 1


def test_gradient_boosting_class_weight_training(db_session, tmp_path, monkeypatch):
    dataset_path = Path(__file__).resolve().parents[1] / "datasets" / "home_credit_sample.csv"
    df = pd.read_csv(dataset_path)
    dataset = DatasetRecord(
        name="Home Credit-like Synthetic Sample", filename=dataset_path.name, file_path=str(dataset_path),
        dataset_type="home_credit", row_count=len(df), column_count=len(df.columns), target_column="TARGET",
        columns_metadata="{}",
        class_distribution=json.dumps({str(k): int(v) for k, v in df["TARGET"].value_counts().to_dict().items()}),
        is_preloaded=True,
    )
    db_session.add(dataset)
    db_session.commit()
    db_session.refresh(dataset)
    monkeypatch.setattr(settings, "SAVED_MODELS_DIR", tmp_path / "gb_models")

    feature_columns = [column for column in df.columns if column not in {"TARGET", "SK_ID_CURR"}]
    request = TrainModelRequest(
        name="Gradient Boosting stage test",
        algorithm="Gradient Boosting",
        dataset_id=dataset.id,
        target_column="TARGET",
        feature_columns=feature_columns,
        imbalance_strategy="class_weight",
        test_size=0.2,
        random_state=17,
        hyperparameters=HyperparametersConfig(n_estimators=20, max_depth=3, min_samples_split=2),
    )
    model = ModelService.train_model(db_session, request)

    assert Path(model.model_path).is_file()
    assert model.algorithm == "Gradient Boosting"
    assert set(model.get_classes()) == {"Low Risk", "Medium Risk", "High Risk"}
    assert model.get_metrics().get("cv_mean_accuracy") is not None


def test_preprocessor_transform_supports_older_saved_artifact_shape():
    import numpy as np
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from app.ml.preprocessor import PreprocessingPipeline

    training_frame = pd.DataFrame({"income": [10.0, 20.0, 30.0], "housing": ["own", "rent", "own"]})
    legacy_transformer = ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), ["income"]),
            ("cat", Pipeline([("imputer", SimpleImputer(strategy="constant", fill_value="missing")), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), ["housing"]),
        ]
    )
    legacy_transformer.fit(training_frame)

    legacy_object = object.__new__(PreprocessingPipeline)
    legacy_object.column_transformer = legacy_transformer
    legacy_object.numeric_features = ["income"]
    legacy_object.categorical_features = ["housing"]
    prediction_frame = pd.DataFrame({"income": [None], "housing": [None]})
    transformed = legacy_object.transform(prediction_frame)
    assert transformed.shape[0] == 1
    assert np.isfinite(transformed).all()
