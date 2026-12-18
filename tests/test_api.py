import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database.session import init_db, SessionLocal
from backend.app.database.seed import seed_default_datasets

@pytest.fixture(scope="session", autouse=True)
def setup_database():
    init_db()
    db = SessionLocal()
    seed_default_datasets(db)
    db.close()

client = TestClient(app)

def test_health_check():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

def test_get_dashboard():
    res = client.get("/api/dashboard")
    assert res.status_code == 200
    data = res.json()
    assert "total_records" in data
    assert "risk_pie_chart" in data

def test_get_datasets():
    res = client.get("/api/datasets")
    assert res.status_code == 200
    datasets = res.json()
    assert len(datasets) >= 2

def test_train_model_and_predict():
    # 1. Fetch available datasets
    datasets = client.get("/api/datasets").json()
    ds_id = datasets[0]["id"]
    target_col = datasets[0]["target_column"]

    # 2. Train model
    train_payload = {
        "name": "PyTest Random Forest",
        "algorithm": "Random Forest",
        "dataset_id": ds_id,
        "target_column": target_col,
        "feature_columns": ["duration", "credit_amount", "checking_status", "savings_status", "age"] if "duration" in str(datasets[0]) else ["AMT_CREDIT", "AMT_INCOME_TOTAL", "EXT_SOURCE_2"],
        "imbalance_strategy": "none",
        "test_size": 0.2,
        "random_state": 42,
        "hyperparameters": {
            "n_estimators": 10,
            "max_depth": 4,
            "min_samples_split": 2
        }
    }
    train_res = client.post("/api/models/train", json=train_payload)
    assert train_res.status_code == 200
    model_data = train_res.json()
    model_id = model_data["id"]

    # 3. Fetch schema
    schema_res = client.get(f"/api/models/{model_id}/schema")
    assert schema_res.status_code == 200
    schema = schema_res.json()

    # 4. Predict
    test_features = {f["name"]: f["default_value"] for f in schema["features"]}
    pred_payload = {
        "model_id": model_id,
        "applicant_name": "Test User",
        "features": test_features
    }
    pred_res = client.post("/api/predict", json=pred_payload)
    assert pred_res.status_code == 200
    pred = pred_res.json()
    assert "predicted_class" in pred
    assert "confidence" in pred
    assert "probabilities" in pred

    # 5. List Predictions
    list_res = client.get("/api/predictions")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 6. Compare Models
    comp_res = client.get("/api/compare-models")
    assert comp_res.status_code == 200
    assert "models" in comp_res.json()
