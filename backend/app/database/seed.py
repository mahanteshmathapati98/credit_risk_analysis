import os
import json
import random
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from ..core.config import settings
from ..models.entities import DatasetRecord
from ..ml.adapters import GermanCreditAdapter, HomeCreditAdapter

def generate_german_credit_data(n_samples: int = 1000) -> pd.DataFrame:
    rng = random.Random(42)
    np_rng = np.random.default_rng(42)

    checking_statuses = ['<0', '0<=X<200', '>=200', 'no checking']
    credit_histories = [
        'critical/other existing credit', 'existing paid',
        'delayed previously', 'no credits/all paid', 'all paid'
    ]
    purposes = [
        'radio/tv', 'education', 'furniture/equipment', 'new car',
        'used car', 'business', 'repairs', 'other'
    ]
    savings_statuses = ['<100', '100<=X<500', '500<=X<1000', '>=1000', 'no known savings']
    employments = ['unemployed', '<1', '1<=X<4', '4<=X<7', '>=7']
    personal_statuses = ['male single', 'female div/dep/mar', 'male mar/wid', 'male div/sep']
    other_parties_list = ['none', 'guarantor', 'co-applicant']
    property_magnitudes = ['real estate', 'life insurance', 'car', 'no known property']
    other_payment_plans_list = ['none', 'bank', 'stores']
    housings = ['own', 'rent', 'for free']
    jobs = ['unskilled resident', 'skilled', 'high qualif/self emp/mgmt', 'unemp/unskilled non res']

    rows = []
    for i in range(n_samples):
        # Correlated feature generation reflecting real credit risk mechanics
        is_risky_applicant = rng.random() < 0.30

        if is_risky_applicant:
            checking = rng.choices(checking_statuses, weights=[0.45, 0.35, 0.05, 0.15])[0]
            savings = rng.choices(savings_statuses, weights=[0.60, 0.20, 0.05, 0.02, 0.13])[0]
            duration = int(np_rng.gamma(shape=4.0, scale=8.0)) + 6
            duration = min(72, max(6, duration))
            amount = int(np_rng.lognormal(mean=8.2, sigma=0.6))
            amount = min(18400, max(400, amount))
            history = rng.choices(credit_histories, weights=[0.40, 0.20, 0.30, 0.05, 0.05])[0]
            credit_risk = "bad"
        else:
            checking = rng.choices(checking_statuses, weights=[0.15, 0.25, 0.20, 0.40])[0]
            savings = rng.choices(savings_statuses, weights=[0.30, 0.30, 0.15, 0.15, 0.10])[0]
            duration = int(np_rng.gamma(shape=2.5, scale=6.0)) + 4
            duration = min(48, max(4, duration))
            amount = int(np_rng.lognormal(mean=7.5, sigma=0.5))
            amount = min(12000, max(250, amount))
            history = rng.choices(credit_histories, weights=[0.10, 0.65, 0.10, 0.10, 0.05])[0]
            credit_risk = "good"

        age = int(np_rng.normal(loc=36 if not is_risky_applicant else 30, scale=10))
        age = min(75, max(19, age))
        employment = rng.choices(employments, weights=[0.07, 0.18, 0.35, 0.20, 0.20])[0]
        installment_commitment = rng.choices([1, 2, 3, 4], weights=[0.15, 0.25, 0.25, 0.35])[0]
        purpose = rng.choice(purposes)
        personal_status = rng.choice(personal_statuses)
        other_parties = rng.choices(other_parties_list, weights=[0.85, 0.10, 0.05])[0]
        residence_since = rng.choice([1, 2, 3, 4])
        property_magnitude = rng.choice(property_magnitudes)
        other_payment_plans = rng.choices(other_payment_plans_list, weights=[0.80, 0.15, 0.05])[0]
        housing = rng.choices(housings, weights=[0.70, 0.20, 0.10])[0]
        existing_credits = rng.choices([1, 2, 3, 4], weights=[0.60, 0.30, 0.08, 0.02])[0]
        job = rng.choices(jobs, weights=[0.20, 0.63, 0.15, 0.02])[0]
        num_dependents = rng.choices([1, 2], weights=[0.84, 0.16])[0]
        own_telephone = rng.choices(['yes', 'none'], weights=[0.40, 0.60])[0]
        foreign_worker = rng.choices(['yes', 'no'], weights=[0.96, 0.04])[0]

        rows.append({
            "checking_status": checking,
            "duration": duration,
            "credit_history": history,
            "purpose": purpose,
            "credit_amount": amount,
            "savings_status": savings,
            "employment": employment,
            "installment_commitment": installment_commitment,
            "personal_status": personal_status,
            "other_parties": other_parties,
            "residence_since": residence_since,
            "property_magnitude": property_magnitude,
            "age": age,
            "other_payment_plans": other_payment_plans,
            "housing": housing,
            "existing_credits": existing_credits,
            "job": job,
            "num_dependents": num_dependents,
            "own_telephone": own_telephone,
            "foreign_worker": foreign_worker,
            "credit_risk": credit_risk
        })

    return pd.DataFrame(rows)

def generate_home_credit_data(n_samples: int = 1000) -> pd.DataFrame:
    rng = random.Random(101)
    np_rng = np.random.default_rng(101)

    income_types = ['Working', 'Commercial associate', 'Pensioner', 'State servant']
    education_types = [
        'Secondary / secondary special', 'Higher education',
        'Incomplete higher', 'Lower secondary'
    ]
    family_statuses = ['Married', 'Single / not married', 'Civil marriage', 'Separated', 'Widow']
    housing_types = ['House / apartment', 'With parents', 'Municipal apartment', 'Rented apartment']

    rows = []
    for i in range(n_samples):
        is_default = rng.random() < 0.15  # Home credit typical default rate ~15%

        income = int(np_rng.lognormal(mean=12.0, sigma=0.5))
        income = min(1500000, max(30000, income))

        if is_default:
            credit = int(income * np_rng.uniform(2.5, 6.0))
            ext_source_2 = round(float(np_rng.beta(a=2.0, b=5.0)), 4)
            ext_source_3 = round(float(np_rng.beta(a=2.0, b=4.5)), 4)
            target = 1
        else:
            credit = int(income * np_rng.uniform(1.0, 3.5))
            ext_source_2 = round(float(np_rng.beta(a=5.0, b=3.0)), 4)
            ext_source_3 = round(float(np_rng.beta(a=4.5, b=3.0)), 4)
            target = 0

        annuity = int(credit / np_rng.uniform(10.0, 25.0))
        age_years = int(np_rng.normal(loc=42, scale=11))
        age_years = min(68, max(21, age_years))
        days_birth = -int(age_years * 365)
        
        employed_years = int(np_rng.exponential(scale=6))
        employed_years = min(age_years - 18, max(0, employed_years))
        days_employed = -int(employed_years * 365) if employed_years > 0 else 365243

        rows.append({
            "SK_ID_CURR": 100000 + i,
            "AMT_INCOME_TOTAL": income,
            "AMT_CREDIT": credit,
            "AMT_ANNUITY": annuity,
            "DAYS_BIRTH": days_birth,
            "DAYS_EMPLOYED": days_employed,
            "NAME_INCOME_TYPE": rng.choice(income_types),
            "NAME_EDUCATION_TYPE": rng.choices(education_types, weights=[0.70, 0.22, 0.05, 0.03])[0],
            "NAME_FAMILY_STATUS": rng.choice(family_statuses),
            "NAME_HOUSING_TYPE": rng.choices(housing_types, weights=[0.85, 0.08, 0.04, 0.03])[0],
            "EXT_SOURCE_2": ext_source_2,
            "EXT_SOURCE_3": ext_source_3,
            "TARGET": target
        })

    return pd.DataFrame(rows)


def _atomic_write_seed_csv(df: pd.DataFrame, path):
    """Write the seeded CSV safely without leaving a partially written file."""
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.stem}_", suffix=".tmp", dir=str(path.parent))
    os.close(fd)
    try:
        df.to_csv(temp_name, index=False)
        os.replace(temp_name, path)
    except Exception:
        if os.path.exists(temp_name):
            os.remove(temp_name)
        raise


def _normalised_target_values(series: pd.Series) -> set[str]:
    values = set()
    for value in series.dropna().unique():
        label = str(value).strip().lower()
        if label.endswith(".0"):
            try:
                numeric = float(label)
                if numeric.is_integer():
                    label = str(int(numeric))
            except ValueError:
                pass
        values.add(label)
    return values


def _ensure_preloaded_dataset(
    db: Session,
    *,
    dataset_type: str,
    path,
    target_column: str,
    display_name: str,
    generator,
    adapter,
):
    """Register one sample dataset exactly once; never re-map a registered CSV."""
    existing = (
        db.query(DatasetRecord)
        .filter(DatasetRecord.dataset_type == dataset_type, DatasetRecord.is_preloaded.is_(True))
        .first()
    )
    if existing:
        # Make the fact that these are generated teaching samples explicit.
        if existing.name in {
            "German Credit Risk Dataset (UCI)",
            "Home Credit Default Risk (Sample)",
        }:
            existing.name = display_name
            db.commit()
        return existing

    if path.is_file():
        df = pd.read_csv(path)
    else:
        df = generator(1000)

    # If a sample CSV survived a DB reset, it may already contain derived labels.
    # In that case, preserve it; otherwise derive labels once from the source target.
    if target_column not in df.columns:
        raise ValueError(f"Seed dataset {path.name} does not contain target column '{target_column}'.")

    risk_labels = {"low risk", "medium risk", "high risk"}
    observed = _normalised_target_values(df[target_column])
    if observed and observed.issubset(risk_labels):
        distribution = {
            str(key): int(value)
            for key, value in df[target_column].value_counts(dropna=True).to_dict().items()
        }
        final_df = df
    else:
        final_df, info = adapter.apply_label_strategy(df, target_column, "three_class")
        distribution = info["class_distribution"]
        _atomic_write_seed_csv(final_df, path)

    inspected = adapter.inspect(final_df)
    record = DatasetRecord(
        name=display_name,
        filename=path.name,
        file_path=str(path),
        dataset_type=dataset_type,
        row_count=len(final_df),
        column_count=len(final_df.columns),
        target_column=target_column,
        columns_metadata=json.dumps(inspected["columns"], ensure_ascii=False),
        class_distribution=json.dumps(distribution, ensure_ascii=False),
        is_preloaded=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def seed_default_datasets(db: Session):
    """Idempotently register generated sample datasets without remapping them."""
    german_path = settings.DATASETS_DIR / "german_credit.csv"
    home_path = settings.DATASETS_DIR / "home_credit_sample.csv"

    _ensure_preloaded_dataset(
        db,
        dataset_type="german_credit",
        path=german_path,
        target_column="credit_risk",
        display_name="German Credit-like Synthetic Sample",
        generator=generate_german_credit_data,
        adapter=GermanCreditAdapter(),
    )
    _ensure_preloaded_dataset(
        db,
        dataset_type="home_credit",
        path=home_path,
        target_column="TARGET",
        display_name="Home Credit-like Synthetic Sample",
        generator=generate_home_credit_data,
        adapter=HomeCreditAdapter(),
    )
