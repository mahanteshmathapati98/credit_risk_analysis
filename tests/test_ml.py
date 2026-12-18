import os
import pytest
import pandas as pd
import numpy as np
from backend.app.ml.trainer import ModelTrainingPipeline
from backend.app.ml.predictor import RiskPredictor
from backend.app.database.seed import generate_german_credit_data

def test_random_forest_training_and_prediction(tmp_path):
    df = generate_german_credit_data(100)
    save_path = str(tmp_path / "test_rf_model.joblib")

    trainer = ModelTrainingPipeline(
        algorithm="Random Forest",
        hyperparameters={"n_estimators": 20, "max_depth": 5, "min_samples_split": 2},
        imbalance_strategy="none",
        test_size=0.2,
        random_state=42
    )

    feature_cols = ["duration", "credit_amount", "checking_status", "savings_status", "age"]
    results = trainer.train_and_evaluate(df, feature_cols, "credit_risk", save_path)

    assert os.path.exists(save_path)
    eval_data = results["evaluation"]
    assert "accuracy" in eval_data
    assert "confusion_matrix" in eval_data
    assert "per_class_metrics" in eval_data
    assert 0.0 <= eval_data["accuracy"] <= 1.0

    # Test Prediction
    predictor = RiskPredictor(save_path)
    sample_applicant = {
        "duration": 24,
        "credit_amount": 2500,
        "checking_status": "<0",
        "savings_status": "<100",
        "age": 35
    }
    pred_res = predictor.predict(sample_applicant)
    assert "predicted_class" in pred_res
    assert "confidence" in pred_res
    assert "probabilities" in pred_res
    assert len(pred_res["key_factors"]) > 0

def test_gradient_boosting_training(tmp_path):
    df = generate_german_credit_data(100)
    save_path = str(tmp_path / "test_gb_model.joblib")

    trainer = ModelTrainingPipeline(
        algorithm="Gradient Boosting",
        hyperparameters={"n_estimators": 15, "max_depth": 3, "learning_rate": 0.1},
        imbalance_strategy="none",
        test_size=0.2,
        random_state=42
    )

    feature_cols = ["duration", "credit_amount", "checking_status", "savings_status", "age"]
    results = trainer.train_and_evaluate(df, feature_cols, "credit_risk", save_path)

    assert os.path.exists(save_path)
    eval_data = results["evaluation"]
    assert eval_data["accuracy"] > 0
