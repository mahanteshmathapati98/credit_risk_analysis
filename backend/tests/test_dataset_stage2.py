import io
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from starlette.datastructures import UploadFile

from app.core.config import settings
from app.database.seed import seed_default_datasets
from app.database.session import Base
from app.ml.adapters import GenericAdapter, GermanCreditAdapter, HomeCreditAdapter
from app.models.entities import DatasetRecord
from app.services.dataset_service import DatasetService


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_german_three_class_mapping_is_idempotent():
    source = pd.read_csv(Path(__file__).resolve().parents[1] / "datasets" / "german_credit.csv")
    before = source["credit_risk"].value_counts().to_dict()
    result, info = GermanCreditAdapter().apply_label_strategy(source, "credit_risk", "three_class")
    assert result["credit_risk"].value_counts().to_dict() == before
    assert info["class_distribution"] == {str(key): int(value) for key, value in before.items()}


def test_home_credit_three_class_mapping_is_idempotent_and_handles_float_targets():
    source = pd.read_csv(Path(__file__).resolve().parents[1] / "datasets" / "home_credit_sample.csv")
    before = source["TARGET"].value_counts().to_dict()
    result, _ = HomeCreditAdapter().apply_label_strategy(source, "TARGET", "three_class")
    assert result["TARGET"].value_counts().to_dict() == before

    float_source = pd.DataFrame({
        "TARGET": [0.0, 1.0],
        "EXT_SOURCE_2": [0.8, 0.2],
        "AMT_CREDIT": [100, 100],
        "AMT_INCOME_TOTAL": [100, 100],
    })
    mapped, _ = HomeCreditAdapter().apply_label_strategy(float_source, "TARGET", "three_class")
    assert mapped["TARGET"].tolist() == ["Low Risk", "High Risk"]


def test_ambiguous_custom_binary_labels_are_rejected():
    with pytest.raises(ValueError, match="unambiguous"):
        GenericAdapter().apply_label_strategy(
            pd.DataFrame({"outcome": ["A", "B"]}), "outcome", "binary"
        )


def test_unknown_german_binary_labels_are_rejected():
    with pytest.raises(ValueError, match="unsupported target values"):
        GermanCreditAdapter().apply_label_strategy(
            pd.DataFrame({"credit_risk": ["good", "unknown"]}), "credit_risk", "binary"
        )


def test_upload_sanitizes_filename_and_registers_dataset(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATASETS_DIR", tmp_path)
    csv_bytes = pd.DataFrame({
        "amount": range(10, 30),
        "category": ["stable", "low"] * 10,
        "risk": ["good", "bad"] * 10,
    }).to_csv(index=False).encode("utf-8")
    upload = UploadFile(file=io.BytesIO(csv_bytes), filename="../../my-data.csv")

    record = DatasetService.upload(db_session, upload, "Sample dataset", "custom_csv")
    assert record.row_count == 20
    assert record.target_column == "risk"
    assert Path(record.file_path).is_file()
    assert Path(record.file_path).name.endswith("_my-data.csv")
    assert ".." not in Path(record.file_path).name


def test_upload_enforces_size_limit(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATASETS_DIR", tmp_path)
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)
    upload = UploadFile(file=io.BytesIO(b"x" * (1024 * 1024 + 1)), filename="too-large.csv")

    with pytest.raises(HTTPException) as error:
        DatasetService.upload(db_session, upload, "Too large", "custom_csv")
    assert error.value.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_clean_refreshes_metadata_and_class_distribution(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATASETS_DIR", tmp_path)
    frame = pd.DataFrame({
        "amount": [1, 2, 2, None, 5, 6, 7, 8, 9, 10, 11, 12],
        "category": ["a", "b", "b", "a", None, "b", "a", "a", "b", "a", "b", "a"],
        "risk": ["good", "bad", "bad", "good", "good", "bad", "good", "good", "bad", "good", "bad", "good"],
    })
    path = tmp_path / "clean.csv"
    frame.to_csv(path, index=False)
    record = DatasetRecord(
        name="Cleaning test", filename=path.name, file_path=str(path), dataset_type="custom_csv",
        row_count=len(frame), column_count=len(frame.columns), target_column="risk",
        columns_metadata="{}", class_distribution="{}", is_preloaded=False,
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    result = DatasetService.clean(db_session, record.id, "impute", True)
    final_frame = pd.read_csv(path)
    db_session.refresh(record)

    assert result["duplicates_removed"] == 1
    assert final_frame.isna().sum().sum() == 0
    assert final_frame.duplicated().sum() == 0
    assert json.loads(record.class_distribution) == {
        str(key): int(value) for key, value in final_frame["risk"].value_counts().to_dict().items()
    }


def test_keep_labels_does_not_rewrite_csv(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATASETS_DIR", tmp_path)
    path = tmp_path / "keep.csv"
    pd.DataFrame({"feature": range(10), "target": ["A", "B"] * 5}).to_csv(path, index=False)
    record = DatasetRecord(
        name="Keep test", filename=path.name, file_path=str(path), dataset_type="custom_csv",
        row_count=10, column_count=2, target_column="target", columns_metadata="{}",
        class_distribution="{}", is_preloaded=False,
    )
    db_session.add(record)
    db_session.commit()
    before = path.read_bytes()

    DatasetService.map_labels(db_session, record.id, "target", "keep")
    assert path.read_bytes() == before


def test_seeding_is_repeatable_and_recovers_partial_seed(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATASETS_DIR", tmp_path)
    source_dir = Path(__file__).resolve().parents[1] / "datasets"
    shutil.copy2(source_dir / "german_credit.csv", tmp_path / "german_credit.csv")
    shutil.copy2(source_dir / "home_credit_sample.csv", tmp_path / "home_credit_sample.csv")

    german_before = pd.read_csv(tmp_path / "german_credit.csv")["credit_risk"].value_counts().to_dict()
    home_before = pd.read_csv(tmp_path / "home_credit_sample.csv")["TARGET"].value_counts().to_dict()

    seed_default_datasets(db_session)
    home_record = db_session.query(DatasetRecord).filter_by(dataset_type="home_credit", is_preloaded=True).one()
    db_session.delete(home_record)
    db_session.commit()
    seed_default_datasets(db_session)
    seed_default_datasets(db_session)

    records = db_session.query(DatasetRecord).filter_by(is_preloaded=True).all()
    assert len(records) == 2
    assert {record.name for record in records} == {
        "German Credit-like Synthetic Sample", "Home Credit-like Synthetic Sample"
    }
    assert pd.read_csv(tmp_path / "german_credit.csv")["credit_risk"].value_counts().to_dict() == german_before
    assert pd.read_csv(tmp_path / "home_credit_sample.csv")["TARGET"].value_counts().to_dict() == home_before


def test_imputation_never_fabricates_missing_target_labels(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATASETS_DIR", tmp_path)
    frame = pd.DataFrame({
        "amount": [float(value) for value in range(12)],
        "category": ["a", "b"] * 6,
        "risk": ["good", "bad"] * 5 + [None, "bad"],
    })
    frame.loc[2, "amount"] = None
    path = tmp_path / "missing_target.csv"
    frame.to_csv(path, index=False)
    record = DatasetRecord(
        name="Missing target test", filename=path.name, file_path=str(path), dataset_type="custom_csv",
        row_count=len(frame), column_count=len(frame.columns), target_column="risk",
        columns_metadata="{}", class_distribution="{}", is_preloaded=False,
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    result = DatasetService.clean(db_session, record.id, "impute", False)
    cleaned = pd.read_csv(path)
    assert result["target_rows_removed"] == 1
    assert cleaned["risk"].notna().all()
    assert "Unknown" not in cleaned["risk"].astype(str).unique()
    assert cleaned["amount"].isna().sum() == 0
