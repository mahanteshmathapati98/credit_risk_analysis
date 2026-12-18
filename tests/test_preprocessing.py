import pytest
import pandas as pd
import numpy as np
from backend.app.ml.adapters import GermanCreditAdapter, HomeCreditAdapter, GenericAdapter
from backend.app.ml.preprocessor import PreprocessingPipeline

def test_german_credit_adapter_inspection():
    df = pd.DataFrame({
        "duration": [12, 24, 36],
        "credit_amount": [1000, 2000, 3000],
        "checking_status": ["<0", "0<=X<200", ">=200"],
        "credit_risk": ["good", "bad", "good"]
    })
    adapter = GermanCreditAdapter()
    info = adapter.inspect(df)
    assert info["row_count"] == 3
    assert info["column_count"] == 4
    assert "duration" in info["numeric_columns"]
    assert "checking_status" in info["categorical_columns"]

def test_german_credit_label_strategy_three_class():
    df = pd.DataFrame({
        "duration": [12, 48, 12],
        "credit_amount": [1000, 8000, 1200],
        "checking_status": [">=200", "<0", "no checking"],
        "savings_status": [">=1000", "<100", "100<=X<500"],
        "credit_risk": ["good", "good", "bad"]
    })
    adapter = GermanCreditAdapter()
    df_mapped, meta = adapter.apply_label_strategy(df, "credit_risk", "three_class")
    
    assert "strategy" in meta
    assert meta["strategy"] == "three_class"
    assert "High Risk" in df_mapped["credit_risk"].values
    assert "Medium Risk" in df_mapped["credit_risk"].values
    assert "Low Risk" in df_mapped["credit_risk"].values

def test_preprocessing_pipeline_no_leakage():
    df = pd.DataFrame({
        "num1": [10.0, 20.0, np.nan, 40.0, 50.0],
        "cat1": ["A", "B", "A", np.nan, "B"],
        "target": ["Low Risk", "High Risk", "Low Risk", "High Risk", "Low Risk"]
    })
    X = df[["num1", "cat1"]]
    y = df["target"]

    pipeline = PreprocessingPipeline(
        numeric_features=["num1"],
        categorical_features=["cat1"],
        imbalance_strategy="none"
    )

    X_trans, y_trans, weights = pipeline.fit_transform(X, y)
    assert X_trans.shape[0] == 5
    assert not np.isnan(X_trans).any()
    
    # Transform new data
    new_X = pd.DataFrame({"num1": [25.0], "cat1": ["A"]})
    new_trans = pipeline.transform(new_X)
    assert new_trans.shape[0] == 1
    assert not np.isnan(new_trans).any()
