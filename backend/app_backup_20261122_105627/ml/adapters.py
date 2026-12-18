import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any, Optional

class BaseDatasetAdapter:
    """Base adapter class for dataset schema standardization and documented label mapping."""
    
    def inspect(self, df: pd.DataFrame) -> Dict[str, Any]:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()
        
        columns_info = {}
        for col in df.columns:
            non_null = int(df[col].count())
            null_count = int(df[col].isna().sum())
            unique_count = int(df[col].nunique())
            sample_vals = df[col].dropna().unique()[:5].tolist()
            # Convert numpy types to python native types
            sample_vals = [int(v) if isinstance(v, (np.integer, int)) else float(v) if isinstance(v, (np.floating, float)) else str(v) for v in sample_vals]
            
            is_num = col in numeric_cols
            columns_info[col] = {
                "name": col,
                "data_type": "numeric" if is_num else "categorical",
                "non_null_count": non_null,
                "null_count": null_count,
                "null_percentage": round((null_count / len(df)) * 100, 2) if len(df) > 0 else 0,
                "unique_count": unique_count,
                "sample_values": sample_vals,
                "is_target_candidate": unique_count <= 10
            }
            
        return {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": columns_info,
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols
        }

    def apply_label_strategy(self, df: pd.DataFrame, target_col: str, strategy: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        raise NotImplementedError


class GermanCreditAdapter(BaseDatasetAdapter):
    """
    Adapter for the German Credit Dataset (UCI Statlog).
    Originally contains binary credit labels ('good' and 'bad', or 1 and 2).
    
    Documented 3-Class Derivation:
    - High Risk: Applicants with original 'bad' repayment history.
    - Medium Risk: Applicants labeled 'good' originally, but who present elevated financial vulnerability:
      e.g. checking status has negative/low balance ('<0' or '0<=X<200') combined with low savings or high credit amount.
    - Low Risk: Applicants labeled 'good' with solid reserves and stable credit standing.
    """
    
    def apply_label_strategy(self, df: pd.DataFrame, target_col: str, strategy: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        df_processed = df.copy()
        
        # Normalize target column values if string or int
        orig_series = df_processed[target_col].astype(str).str.strip().str.lower()
        
        if strategy == "binary":
            mapping = {
                "good": "Low Risk",
                "1": "Low Risk",
                "bad": "High Risk",
                "2": "High Risk"
            }
            df_processed[target_col] = orig_series.map(lambda x: mapping.get(x, "High Risk" if "bad" in x or x == "2" else "Low Risk"))
            rationale = "Binary mapping: Good credit maps to 'Low Risk', Bad credit maps to 'High Risk'."
            
        elif strategy == "three_class":
            # Documented 3-class derivation rule
            labels = []
            for idx, row in df_processed.iterrows():
                val = str(row[target_col]).strip().lower()
                is_bad = val in ["bad", "2", "high risk"]
                if is_bad:
                    labels.append("High Risk")
                else:
                    # Check financial stress factors
                    chk = str(row.get("checking_status", "")).strip().lower()
                    sav = str(row.get("savings_status", "")).strip().lower()
                    amt = float(row.get("credit_amount", 0)) if pd.notnull(row.get("credit_amount")) else 0
                    duration = float(row.get("duration", 0)) if pd.notnull(row.get("duration")) else 0
                    
                    # Elevated stress conditions
                    has_debt_chk = "<0" in chk or "0<=x<200" in chk
                    low_savings = "<100" in sav or "no known" in sav
                    high_exposure = amt > 4000 or duration > 36
                    
                    if has_debt_chk and (low_savings or high_exposure):
                        labels.append("Medium Risk")
                    else:
                        labels.append("Low Risk")
                        
            df_processed[target_col] = labels
            rationale = (
                "Explicit 3-Class Mapping Strategy: Original 'bad' credit applicants are classified as 'High Risk'. "
                "Original 'good' credit applicants with negative/borderline checking accounts combined with "
                "low savings or high loan commitments (>4000 DM or >36 months) are mapped to 'Medium Risk' (project-defined). "
                "The remaining good applicants are mapped to 'Low Risk'."
            )
        else:
            # Keep as is
            rationale = f"Original target column '{target_col}' retained without mapping."

        class_dist = df_processed[target_col].value_counts().to_dict()
        return df_processed, {
            "strategy": strategy,
            "target_column": target_col,
            "rationale": rationale,
            "class_distribution": {str(k): int(v) for k, v in class_dist.items()}
        }


class HomeCreditAdapter(BaseDatasetAdapter):
    """
    Adapter for Home Credit Default Risk dataset (Kaggle).
    Original target is binary TARGET (0 = Repaid, 1 = Default / Difficulty).
    
    Documented 3-Class Derivation:
    - High Risk: Target = 1 (Default / Payment Difficulty).
    - Medium Risk: Target = 0 (Repaid), but with elevated risk markers (EXT_SOURCE_2 < 0.4 or High Debt-to-Income).
    - Low Risk: Target = 0 with high external credit bureau rating (EXT_SOURCE_2 >= 0.4).
    """

    def apply_label_strategy(self, df: pd.DataFrame, target_col: str, strategy: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        df_processed = df.copy()
        orig_series = df_processed[target_col].astype(str).str.strip()
        
        if strategy == "binary":
            mapping = {
                "0": "Low Risk",
                "1": "High Risk",
                "repaid": "Low Risk",
                "default": "High Risk"
            }
            df_processed[target_col] = orig_series.map(lambda x: mapping.get(x, "High Risk" if x in ["1", "default"] else "Low Risk"))
            rationale = "Binary mapping: 0 (Repaid) -> 'Low Risk', 1 (Default) -> 'High Risk'."
            
        elif strategy == "three_class":
            labels = []
            for idx, row in df_processed.iterrows():
                val = str(row[target_col]).strip()
                if val in ["1", "default", "high risk"]:
                    labels.append("High Risk")
                else:
                    ext2 = row.get("EXT_SOURCE_2")
                    credit = row.get("AMT_CREDIT", 0)
                    income = row.get("AMT_INCOME_TOTAL", 1)
                    
                    try:
                        ext2_val = float(ext2) if pd.notnull(ext2) else 0.5
                    except Exception:
                        ext2_val = 0.5
                        
                    try:
                        dti = float(credit) / float(income) if float(income) > 0 else 0
                    except Exception:
                        dti = 0
                        
                    # If bureau rating is low (< 0.38) or credit is more than 3.5x annual income
                    if ext2_val < 0.38 or dti > 3.5:
                        labels.append("Medium Risk")
                    else:
                        labels.append("Low Risk")
                        
            df_processed[target_col] = labels
            rationale = (
                "Explicit 3-Class Mapping Strategy: Original TARGET=1 is mapped to 'High Risk'. "
                "TARGET=0 borrowers with low external bureau rating (EXT_SOURCE_2 < 0.38) or debt-to-income > 3.5 "
                "are mapped to 'Medium Risk' (project-defined). The remainder are mapped to 'Low Risk'."
            )
        else:
            rationale = f"Original target column '{target_col}' retained without mapping."

        class_dist = df_processed[target_col].value_counts().to_dict()
        return df_processed, {
            "strategy": strategy,
            "target_column": target_col,
            "rationale": rationale,
            "class_distribution": {str(k): int(v) for k, v in class_dist.items()}
        }


class GenericAdapter(BaseDatasetAdapter):
    """Generic adapter for custom uploaded CSV datasets."""
    
    def apply_label_strategy(self, df: pd.DataFrame, target_col: str, strategy: str, custom_mapping: Optional[Dict[str, str]] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        df_processed = df.copy()
        
        if custom_mapping:
            df_processed[target_col] = df_processed[target_col].astype(str).map(lambda x: custom_mapping.get(x, x))
            rationale = f"Custom label mapping applied: {custom_mapping}"
        elif strategy == "binary":
            unique_vals = df_processed[target_col].dropna().unique()
            if len(unique_vals) == 2:
                # Map first to Low Risk, second to High Risk
                v0, v1 = str(unique_vals[0]), str(unique_vals[1])
                mapping = {v0: "Low Risk", v1: "High Risk"}
                df_processed[target_col] = df_processed[target_col].astype(str).map(mapping)
                rationale = f"Automatic binary mapping: '{v0}' -> Low Risk, '{v1}' -> High Risk"
            else:
                rationale = "Target column did not have exactly 2 distinct classes; preserved as-is."
        else:
            rationale = "Target values kept as original."
            
        class_dist = df_processed[target_col].value_counts().to_dict()
        return df_processed, {
            "strategy": strategy,
            "target_column": target_col,
            "rationale": rationale,
            "class_distribution": {str(k): int(v) for k, v in class_dist.items()}
        }


def get_adapter_for_dataset(dataset_type: str) -> BaseDatasetAdapter:
    if dataset_type == "german_credit":
        return GermanCreditAdapter()
    elif dataset_type == "home_credit":
        return HomeCreditAdapter()
    return GenericAdapter()
