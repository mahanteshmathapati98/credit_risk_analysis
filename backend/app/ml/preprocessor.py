from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight


class PreprocessingPipeline:
    """Train-fitted preprocessing with mixed-type-safe class balancing.

    Imputation values, scaling parameters and category encodings are learned
    only from the training fold. Mixed categorical/numeric data uses SMOTENC
    before one-hot encoding so synthetic rows do not contain fractional dummy
    variables.
    """

    def __init__(
        self,
        numeric_features: List[str],
        categorical_features: List[str],
        imbalance_strategy: str = "none",
        random_state: int = 42,
    ):
        self.numeric_features = list(numeric_features)
        self.categorical_features = list(categorical_features)
        self.imbalance_strategy = imbalance_strategy
        self.random_state = random_state
        self.column_transformer: Optional[ColumnTransformer] = None
        self.transformed_feature_names: List[str] = []
        self.class_labels: List[str] = []
        self.class_distribution_info: Dict[str, Any] = {}
        self.numeric_fill_values: Dict[str, float] = {}
        self.categorical_fill_value = "missing"

    def build_transformer(self) -> ColumnTransformer:
        transformers = []
        if self.numeric_features:
            transformers.append(("num", StandardScaler(), self.numeric_features))
        if self.categorical_features:
            transformers.append((
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                self.categorical_features,
            ))
        return ColumnTransformer(transformers=transformers, remainder="drop")

    def analyze_imbalance(self, y: pd.Series) -> Dict[str, Any]:
        counts = y.value_counts().to_dict()
        total = len(y)
        percentages = {str(key): round((value / total) * 100, 2) for key, value in counts.items()}
        sorted_counts = sorted(counts.items(), key=lambda item: item[1])
        minority = str(sorted_counts[0][0]) if sorted_counts else None
        majority = str(sorted_counts[-1][0]) if sorted_counts else None
        ratio = round(sorted_counts[-1][1] / max(1, sorted_counts[0][1]), 2) if len(sorted_counts) > 1 else 1.0
        imbalanced = ratio > 1.5
        return {
            "total_samples": int(total),
            "class_counts": {str(key): int(value) for key, value in counts.items()},
            "class_percentages": percentages,
            "minority_class": minority,
            "majority_class": majority,
            "imbalance_ratio": f"{ratio}:1",
            "is_imbalanced": imbalanced,
            "notes": (
                f"Class distribution exhibits an imbalance ratio of {ratio}:1. "
                f"Minority class '{minority}' accounts for {percentages.get(minority, 0)}% of data."
                if imbalanced else "Dataset classes are relatively balanced."
            ),
        }

    def _fit_imputers(self, X_train: pd.DataFrame) -> None:
        self.numeric_fill_values = {}
        for column in self.numeric_features:
            numeric_values = pd.to_numeric(X_train[column], errors="coerce")
            numeric_values = numeric_values.replace([np.inf, -np.inf], np.nan)
            median = numeric_values.median()
            self.numeric_fill_values[column] = float(median) if pd.notna(median) else 0.0

    def _impute(self, X: pd.DataFrame) -> pd.DataFrame:
        result = X.copy()
        for column in self.numeric_features:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            result[column] = result[column].replace([np.inf, -np.inf], np.nan)
            result[column] = result[column].fillna(self.numeric_fill_values.get(column, 0.0))
        for column in self.categorical_features:
            result[column] = result[column].where(result[column].notna(), self.categorical_fill_value)
            result[column] = result[column].astype(str)
        return result


    def _resample_training_data(
        self, X_train: pd.DataFrame, y_train: pd.Series
    ) -> Tuple[pd.DataFrame, np.ndarray, Optional[np.ndarray]]:

        original_y = y_train.to_numpy().copy()
        y_values = original_y.copy()

        weights = None
        X_resampled = X_train.copy()

        if self.imbalance_strategy == "class_weight":
            weights = compute_sample_weight(
                class_weight="balanced",
                y=original_y
            )

        elif self.imbalance_strategy == "smote":
            counts = pd.Series(original_y).value_counts()
            smallest_class = int(counts.min()) if not counts.empty else 0

            if len(counts) < 2 or smallest_class < 2:
                weights = compute_sample_weight(
                    class_weight="balanced",
                    y=original_y
                )
            else:
                neighbors = min(5, smallest_class - 1)

                try:
                    from imblearn.over_sampling import (
                        RandomOverSampler,
                        SMOTE,
                        SMOTENC
                    )

                    if self.categorical_features and self.numeric_features:
                        categorical_indices = [
                            X_train.columns.get_loc(col)
                            for col in self.categorical_features
                        ]

                        sampler = SMOTENC(
                            categorical_features=categorical_indices,
                            k_neighbors=neighbors,
                            random_state=self.random_state
                        )

                    elif self.numeric_features:
                        sampler = SMOTE(
                            k_neighbors=neighbors,
                            random_state=self.random_state
                        )

                    else:
                        sampler = RandomOverSampler(
                            random_state=self.random_state
                        )

                    X_values, y_values = sampler.fit_resample(
                        X_train,
                        original_y
                    )

                    X_resampled = pd.DataFrame(
                        X_values,
                        columns=X_train.columns
                    )

                except Exception as error:
                    print(f"SMOTE failed, using class weights: {error}")

                    X_resampled = X_train.copy()
                    y_values = original_y.copy()

                    weights = compute_sample_weight(
                        class_weight="balanced",
                        y=original_y
                    )

        return X_resampled, y_values, weights


    def fit_transform(
        self, X_train: pd.DataFrame, y_train: pd.Series
    ) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        if X_train.empty:
            raise ValueError("No training feature rows were provided.")
        if y_train.isna().any():
            raise ValueError("Target labels contain missing values. Clean the target column before training.")

        self._fit_imputers(X_train)
        X_imputed = self._impute(X_train)
        self.class_labels = sorted(pd.Series(y_train).astype(str).unique().tolist())
        self.class_distribution_info = self.analyze_imbalance(pd.Series(y_train))

        X_balanced, y_balanced, sample_weights = self._resample_training_data(X_imputed, y_train)

        self.column_transformer = self.build_transformer()
        X_transformed = self.column_transformer.fit_transform(X_balanced)

        self.transformed_feature_names = self.column_transformer.get_feature_names_out().tolist()

        return X_transformed, y_balanced, sample_weights

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        if self.column_transformer is None:
            raise ValueError("PreprocessingPipeline is not fitted yet.")

        # Backward compatibility for model artifacts saved before the manual
        # training-fold imputer values were added. Their ColumnTransformer still
        # contains the fitted SimpleImputer steps and must receive raw inputs.
        if not hasattr(self, "numeric_fill_values"):
            return self.column_transformer.transform(X)

        X_imputed = self._impute(X)
        return self.column_transformer.transform(X_imputed)
