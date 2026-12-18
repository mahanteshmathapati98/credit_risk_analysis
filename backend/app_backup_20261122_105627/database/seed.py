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
    random.seed(42)
    np.random.seed(42)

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
        is_risky_applicant = random.random() < 0.30

        if is_risky_applicant:
            checking = random.choices(checking_statuses, weights=[0.45, 0.35, 0.05, 0.15])[0]
            savings = random.choices(savings_statuses, weights=[0.60, 0.20, 0.05, 0.02, 0.13])[0]
            duration = int(np.random.gamma(shape=4.0, scale=8.0)) + 6
            duration = min(72, max(6, duration))
            amount = int(np.random.lognormal(mean=8.2, sigma=0.6))
            amount = min(18400, max(400, amount))
            history = random.choices(credit_histories, weights=[0.40, 0.20, 0.30, 0.05, 0.05])[0]
            credit_risk = "bad"
        else:
            checking = random.choices(checking_statuses, weights=[0.15, 0.25, 0.20, 0.40])[0]
            savings = random.choices(savings_statuses, weights=[0.30, 0.30, 0.15, 0.15, 0.10])[0]
            duration = int(np.random.gamma(shape=2.5, scale=6.0)) + 4
            duration = min(48, max(4, duration))
            amount = int(np.random.lognormal(mean=7.5, sigma=0.5))
            amount = min(12000, max(250, amount))
            history = random.choices(credit_histories, weights=[0.10, 0.65, 0.10, 0.10, 0.05])[0]
            credit_risk = "good"

        age = int(np.random.normal(loc=36 if not is_risky_applicant else 30, scale=10))
        age = min(75, max(19, age))
        employment = random.choices(employments, weights=[0.07, 0.18, 0.35, 0.20, 0.20])[0]
        installment_commitment = random.choices([1, 2, 3, 4], weights=[0.15, 0.25, 0.25, 0.35])[0]
        purpose = random.choice(purposes)
        personal_status = random.choice(personal_statuses)
        other_parties = random.choices(other_parties_list, weights=[0.85, 0.10, 0.05])[0]
        residence_since = random.choice([1, 2, 3, 4])
        property_magnitude = random.choice(property_magnitudes)
        other_payment_plans = random.choices(other_payment_plans_list, weights=[0.80, 0.15, 0.05])[0]
        housing = random.choices(housings, weights=[0.70, 0.20, 0.10])[0]
        existing_credits = random.choices([1, 2, 3, 4], weights=[0.60, 0.30, 0.08, 0.02])[0]
        job = random.choices(jobs, weights=[0.20, 0.63, 0.15, 0.02])[0]
        num_dependents = random.choices([1, 2], weights=[0.84, 0.16])[0]
        own_telephone = random.choices(['yes', 'none'], weights=[0.40, 0.60])[0]
        foreign_worker = random.choices(['yes', 'no'], weights=[0.96, 0.04])[0]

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
    random.seed(101)
    np.random.seed(101)

    income_types = ['Working', 'Commercial associate', 'Pensioner', 'State servant']
    education_types = [
        'Secondary / secondary special', 'Higher education',
        'Incomplete higher', 'Lower secondary'
    ]
    family_statuses = ['Married', 'Single / not married', 'Civil marriage', 'Separated', 'Widow']
    housing_types = ['House / apartment', 'With parents', 'Municipal apartment', 'Rented apartment']

    rows = []
    for i in range(n_samples):
        is_default = random.random() < 0.15  # Home credit typical default rate ~15%

        income = int(np.random.lognormal(mean=12.0, sigma=0.5))
        income = min(1500000, max(30000, income))

        if is_default:
            credit = int(income * np.random.uniform(2.5, 6.0))
            ext_source_2 = round(float(np.random.beta(a=2.0, b=5.0)), 4)
            ext_source_3 = round(float(np.random.beta(a=2.0, b=4.5)), 4)
            target = 1
        else:
            credit = int(income * np.random.uniform(1.0, 3.5))
            ext_source_2 = round(float(np.random.beta(a=5.0, b=3.0)), 4)
            ext_source_3 = round(float(np.random.beta(a=4.5, b=3.0)), 4)
            target = 0

        annuity = int(credit / np.random.uniform(10.0, 25.0))
        age_years = int(np.random.normal(loc=42, scale=11))
        age_years = min(68, max(21, age_years))
        days_birth = -int(age_years * 365)
        
        employed_years = int(np.random.exponential(scale=6))
        employed_years = min(age_years - 18, max(0, employed_years))
        days_employed = -int(employed_years * 365) if employed_years > 0 else 365243

        rows.append({
            "SK_ID_CURR": 100000 + i,
            "AMT_INCOME_TOTAL": income,
            "AMT_CREDIT": credit,
            "AMT_ANNUITY": annuity,
            "DAYS_BIRTH": days_birth,
            "DAYS_EMPLOYED": days_employed,
            "NAME_INCOME_TYPE": random.choice(income_types),
            "NAME_EDUCATION_TYPE": random.choices(education_types, weights=[0.70, 0.22, 0.05, 0.03])[0],
            "NAME_FAMILY_STATUS": random.choice(family_statuses),
            "NAME_HOUSING_TYPE": random.choices(housing_types, weights=[0.85, 0.08, 0.04, 0.03])[0],
            "EXT_SOURCE_2": ext_source_2,
            "EXT_SOURCE_3": ext_source_3,
            "TARGET": target
        })

    return pd.DataFrame(rows)


def seed_default_datasets(db: Session):
    # Check if already seeded
    existing_count = db.query(DatasetRecord).filter(DatasetRecord.is_preloaded == True).count()
    if existing_count >= 2:
        return

    german_path = settings.DATASETS_DIR / "german_credit.csv"
    if not os.path.exists(german_path):
        df_german = generate_german_credit_data(1000)
        df_german.to_csv(german_path, index=False)
    else:
        df_german = pd.read_csv(german_path)

    home_path = settings.DATASETS_DIR / "home_credit_sample.csv"
    if not os.path.exists(home_path):
        df_home = generate_home_credit_data(1000)
        df_home.to_csv(home_path, index=False)
    else:
        df_home = pd.read_csv(home_path)

    # Seed German Credit
    if not db.query(DatasetRecord).filter(DatasetRecord.name == "German Credit Risk Dataset (UCI)").first():
        adapter = GermanCreditAdapter()
        # Apply 3-class mapping derivation by default for richer multi-class learning
        df_german_mapped, info = adapter.apply_label_strategy(df_german, "credit_risk", "three_class")
        df_german_mapped.to_csv(german_path, index=False)
        inspected = adapter.inspect(df_german_mapped)

        rec_german = DatasetRecord(
            name="German Credit Risk Dataset (UCI)",
            filename="german_credit.csv",
            file_path=str(german_path),
            dataset_type="german_credit",
            row_count=len(df_german_mapped),
            column_count=len(df_german_mapped.columns),
            target_column="credit_risk",
            columns_metadata=json.dumps(inspected["columns"]),
            class_distribution=json.dumps(info["class_distribution"]),
            is_preloaded=True
        )
        db.add(rec_german)

    # Seed Home Credit
    if not db.query(DatasetRecord).filter(DatasetRecord.name == "Home Credit Default Risk (Sample)").first():
        adapter_home = HomeCreditAdapter()
        df_home_mapped, info_home = adapter_home.apply_label_strategy(df_home, "TARGET", "three_class")
        df_home_mapped.to_csv(home_path, index=False)
        inspected_home = adapter_home.inspect(df_home_mapped)

        rec_home = DatasetRecord(
            name="Home Credit Default Risk (Sample)",
            filename="home_credit_sample.csv",
            file_path=str(home_path),
            dataset_type="home_credit",
            row_count=len(df_home_mapped),
            column_count=len(df_home_mapped.columns),
            target_column="TARGET",
            columns_metadata=json.dumps(inspected_home["columns"]),
            class_distribution=json.dumps(info_home["class_distribution"]),
            is_preloaded=True
        )
        db.add(rec_home)

    db.commit()
