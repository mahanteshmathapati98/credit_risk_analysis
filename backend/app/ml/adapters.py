from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd


RISK_LABELS = {"Low Risk", "Medium Risk", "High Risk"}


def _normalise_label(value: Any) -> str:
    """Normalise labels read from CSVs, including numeric values such as 1.0."""
    if pd.isna(value):
        return ""
    label = str(value).strip().lower()
    if label.endswith(".0"):
        try:
            number = float(label)
            if number.is_integer():
                label = str(int(number))
        except ValueError:
            pass
    return label


def _distribution(series: pd.Series) -> Dict[str, int]:
    counts = series.value_counts(dropna=True).to_dict()
    return {str(key): int(value) for key, value in counts.items()}


class BaseDatasetAdapter:
    """Base adapter for dataset inspection and documented target-label mapping."""

    def inspect(self, df: pd.DataFrame) -> Dict[str, Any]:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

        columns_info: Dict[str, Dict[str, Any]] = {}
        row_count = len(df)
        for col in df.columns:
            non_null = int(df[col].count())
            null_count = int(df[col].isna().sum())
            unique_count = int(df[col].nunique(dropna=True))
            sample_vals = df[col].dropna().unique()[:5].tolist()
            sample_vals = [
                int(v) if isinstance(v, (np.integer, int))
                else float(v) if isinstance(v, (np.floating, float))
                else str(v)
                for v in sample_vals
            ]
            columns_info[col] = {
                "name": str(col),
                "data_type": "numeric" if col in numeric_cols else "categorical",
                "non_null_count": non_null,
                "null_count": null_count,
                "null_percentage": round((null_count / row_count) * 100, 2) if row_count else 0.0,
                "unique_count": unique_count,
                "sample_values": sample_vals,
                "is_target_candidate": 1 < unique_count <= 20,
            }

        return {
            "row_count": row_count,
            "column_count": len(df.columns),
            "columns": columns_info,
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
        }

    def apply_label_strategy(
        self,
        df: pd.DataFrame,
        target_col: str,
        strategy: str,
        custom_mapping: Optional[Dict[str, str]] = None,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        raise NotImplementedError

    @staticmethod
    def _result(df: pd.DataFrame, target_col: str, strategy: str, rationale: str):
        return df, {
            "strategy": strategy,
            "target_column": target_col,
            "rationale": rationale,
            "class_distribution": _distribution(df[target_col]),
        }

    def _apply_custom_mapping(self, df: pd.DataFrame, target_col: str, mapping: Optional[Dict[str, str]]):
        if not mapping:
            raise ValueError("Custom mapping was selected, but no mapping values were provided.")
        normalised_mapping = {_normalise_label(key): str(value).strip() for key, value in mapping.items()}
        values = df[target_col].map(_normalise_label)
        unique_values = set(values[values != ""].unique())
        missing = unique_values - set(normalised_mapping)
        if missing:
            raise ValueError("Custom mapping is missing target values: " + ", ".join(sorted(missing)))
        if any(not value for value in normalised_mapping.values()):
            raise ValueError("Custom mapping labels cannot be empty.")
        processed = df.copy()
        processed[target_col] = values.map(normalised_mapping)
        return self._result(processed, target_col, "custom", "An explicit custom mapping was applied to every observed target class.")


class GermanCreditAdapter(BaseDatasetAdapter):
    """Adapter for German-credit-like data.

    The source labels are binary (good/bad or 1/2). The Medium Risk tier is a
    project-defined derivation and is not an original UCI class.
    """

    def apply_label_strategy(self, df, target_col, strategy, custom_mapping=None):
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' does not exist.")

        processed = df.copy()
        values = processed[target_col].map(_normalise_label)
        unique_values = set(values[values != ""].unique())

        if strategy == "custom":
            return self._apply_custom_mapping(processed, target_col, custom_mapping)

        if strategy == "keep":
            return self._result(processed, target_col, strategy, "Original target labels were retained unchanged.")

        if strategy == "binary":
            low = {"good", "1", "low risk"}
            high = {"bad", "2", "medium risk", "high risk"}
            unknown = unique_values - low - high
            if unknown:
                raise ValueError(
                    "German-credit binary mapping found unsupported target values: "
                    + ", ".join(sorted(unknown))
                    + ". Keep the labels or provide a custom mapping."
                )
            mapping = {value: "Low Risk" for value in low}
            mapping.update({value: "High Risk" for value in high})
            processed[target_col] = values.map(mapping)
            return self._result(
                processed, target_col, strategy,
                "Binary mapping: original good/1 labels map to Low Risk; bad/2 labels map to High Risk. Existing Medium Risk labels are grouped with High Risk.",
            )

        if strategy == "three_class":
            if unique_values and unique_values.issubset({_normalise_label(v) for v in RISK_LABELS}):
                return self._result(
                    processed, target_col, strategy,
                    "The dataset already contains the project-defined three risk labels; labels were retained unchanged to prevent remapping.",
                )

            source_low = {"good", "1"}
            source_high = {"bad", "2"}
            unknown = unique_values - source_low - source_high
            if unknown:
                raise ValueError(
                    "Three-class German-credit derivation requires original binary labels 'good'/'bad' or 1/2. "
                    "Unsupported values: " + ", ".join(sorted(unknown))
                )

            required = {"checking_status", "savings_status", "credit_amount", "duration"}
            missing = sorted(required - set(processed.columns))
            if missing:
                raise ValueError("Three-class German-credit derivation requires columns: " + ", ".join(missing))

            checking = processed["checking_status"].fillna("").astype(str).str.strip().str.lower()
            savings = processed["savings_status"].fillna("").astype(str).str.strip().str.lower()
            amount = pd.to_numeric(processed["credit_amount"], errors="coerce").fillna(0)
            duration = pd.to_numeric(processed["duration"], errors="coerce").fillna(0)

            labels = []
            for idx, value in values.items():
                if not value:
                    labels.append(np.nan)
                elif value in source_high:
                    labels.append("High Risk")
                else:
                    has_debt_checking = "<0" in checking.loc[idx] or "0<=x<200" in checking.loc[idx]
                    low_savings = "<100" in savings.loc[idx] or "no known" in savings.loc[idx]
                    high_exposure = amount.loc[idx] > 4000 or duration.loc[idx] > 36
                    labels.append("Medium Risk" if has_debt_checking and (low_savings or high_exposure) else "Low Risk")

            processed[target_col] = labels
            return self._result(
                processed, target_col, strategy,
                "Project-defined derivation: original bad/2 labels become High Risk; original good/1 cases with low checking balance combined with low savings or high exposure become Medium Risk; remaining good/1 cases become Low Risk.",
            )

        raise ValueError("Unsupported label strategy. Use 'keep', 'binary', or 'three_class'.")


class HomeCreditAdapter(BaseDatasetAdapter):
    """Adapter for Home-Credit-like data; three-class labels are project-defined."""

    def apply_label_strategy(self, df, target_col, strategy, custom_mapping=None):
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' does not exist.")

        processed = df.copy()
        values = processed[target_col].map(_normalise_label)
        unique_values = set(values[values != ""].unique())

        if strategy == "custom":
            return self._apply_custom_mapping(processed, target_col, custom_mapping)

        if strategy == "keep":
            return self._result(processed, target_col, strategy, "Original target labels were retained unchanged.")

        if strategy == "binary":
            low = {"0", "repaid", "low risk"}
            high = {"1", "default", "high risk", "medium risk"}
            unknown = unique_values - low - high
            if unknown:
                raise ValueError(
                    "Home-Credit binary mapping found unsupported target values: "
                    + ", ".join(sorted(unknown))
                    + ". Keep the labels or provide a custom mapping."
                )
            mapping = {value: "Low Risk" for value in low}
            mapping.update({value: "High Risk" for value in high})
            processed[target_col] = values.map(mapping)
            return self._result(
                processed, target_col, strategy,
                "Binary mapping: original TARGET=0/repaid maps to Low Risk and TARGET=1/default maps to High Risk. Existing Medium Risk labels are grouped with High Risk.",
            )

        if strategy == "three_class":
            if unique_values and unique_values.issubset({_normalise_label(v) for v in RISK_LABELS}):
                return self._result(
                    processed, target_col, strategy,
                    "The dataset already contains the project-defined three risk labels; labels were retained unchanged to prevent remapping.",
                )

            source_low = {"0", "repaid"}
            source_high = {"1", "default"}
            unknown = unique_values - source_low - source_high
            if unknown:
                raise ValueError(
                    "Three-class Home-Credit derivation requires original binary labels 0/1 or repaid/default. "
                    "Unsupported values: " + ", ".join(sorted(unknown))
                )

            required = {"EXT_SOURCE_2", "AMT_CREDIT", "AMT_INCOME_TOTAL"}
            missing = sorted(required - set(processed.columns))
            if missing:
                raise ValueError("Three-class Home-Credit derivation requires columns: " + ", ".join(missing))

            ext2 = pd.to_numeric(processed["EXT_SOURCE_2"], errors="coerce").fillna(0.5)
            credit = pd.to_numeric(processed["AMT_CREDIT"], errors="coerce").fillna(0)
            income = pd.to_numeric(processed["AMT_INCOME_TOTAL"], errors="coerce").replace(0, np.nan)
            dti = (credit / income).replace([np.inf, -np.inf], np.nan).fillna(0)

            labels = []
            for idx, value in values.items():
                if not value:
                    labels.append(np.nan)
                elif value in source_high:
                    labels.append("High Risk")
                else:
                    labels.append("Medium Risk" if ext2.loc[idx] < 0.38 or dti.loc[idx] > 3.5 else "Low Risk")

            processed[target_col] = labels
            return self._result(
                processed, target_col, strategy,
                "Project-defined derivation: original TARGET=1/default becomes High Risk; TARGET=0/repaid with EXT_SOURCE_2 below 0.38 or credit-to-income above 3.5 becomes Medium Risk; remaining cases become Low Risk.",
            )

        raise ValueError("Unsupported label strategy. Use 'keep', 'binary', or 'three_class'.")


class GenericAdapter(BaseDatasetAdapter):
    """Adapter for custom CSVs; ambiguous labels are never assigned arbitrary risk meaning."""

    def apply_label_strategy(self, df, target_col, strategy, custom_mapping=None):
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' does not exist.")

        processed = df.copy()
        values = processed[target_col].map(_normalise_label)
        unique_values = set(values[values != ""].unique())

        if strategy == "keep":
            return self._result(processed, target_col, strategy, "Original target labels were retained unchanged.")

        if strategy == "custom" or custom_mapping:
            if not custom_mapping:
                raise ValueError("Custom mapping was selected, but no mapping values were provided.")
            normalised_mapping = {_normalise_label(k): str(v).strip() for k, v in custom_mapping.items()}
            missing_values = unique_values - set(normalised_mapping)
            if missing_values:
                raise ValueError("Custom mapping is missing target values: " + ", ".join(sorted(missing_values)))
            if any(not value for value in normalised_mapping.values()):
                raise ValueError("Custom mapping labels cannot be empty.")
            processed[target_col] = values.map(normalised_mapping)
            return self._result(processed, target_col, "custom", f"Custom label mapping applied to all observed target classes: {normalised_mapping}")

        if strategy == "binary":
            low_aliases = {"0", "good", "paid", "repaid", "non-default", "nondefault", "low risk", "false"}
            high_aliases = {"1", "bad", "default", "payment difficulty", "high risk", "true"}
            if len(unique_values) != 2 or not unique_values.issubset(low_aliases | high_aliases):
                raise ValueError(
                    "The custom target labels do not have an unambiguous low-risk/high-risk meaning. "
                    "Use 'keep' or supply an explicit custom mapping."
                )
            processed[target_col] = values.map(
                lambda value: "Low Risk" if value in low_aliases else "High Risk"
            )
            return self._result(processed, target_col, strategy, "Binary mapping used recognised low-risk and high-risk label names.")

        raise ValueError("Custom datasets support 'keep', 'binary' for recognised labels, or 'custom' with an explicit mapping.")


def get_adapter_for_dataset(dataset_type: str) -> BaseDatasetAdapter:
    if dataset_type == "german_credit":
        return GermanCreditAdapter()
    if dataset_type == "home_credit":
        return HomeCreditAdapter()
    return GenericAdapter()
