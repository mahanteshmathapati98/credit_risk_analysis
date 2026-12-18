
import joblib
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple


class RiskPredictor:
    def __init__(self, model_path: str):
        self.model_path = model_path
        self.artifact = joblib.load(model_path)

        self.model = self.artifact["model"]
        self.preprocessor = self.artifact["preprocessor"]
        self.algorithm = self.artifact["algorithm"]
        self.feature_cols = self.artifact["feature_cols"]
        self.target_col = self.artifact["target_col"]

        self.classes = [str(c) for c in self.artifact["classes"]]
        self.numeric_features = self.artifact.get("numeric_features", [])
        self.categorical_features = self.artifact.get("categorical_features", [])
        self.feature_importance = self.artifact.get("feature_importance", [])

        # Reference values calculated from training data
        self.reference_values = self.artifact.get("reference_values", {})

    def validate_inputs(
        self,
        input_data: Dict[str, Any]
    ) -> Tuple[pd.DataFrame, List[str]]:

        missing_fields = []
        cleaned_row = {}

        for col in self.feature_cols:
            if col not in input_data or input_data[col] is None or input_data[col] == "":
                missing_fields.append(col)
            else:
                raw_val = input_data[col]

                if col in self.numeric_features:
                    try:
                        cleaned_row[col] = float(raw_val)
                    except (ValueError, TypeError):
                        missing_fields.append(f"{col} (invalid number)")
                else:
                    cleaned_row[col] = str(raw_val)

        if missing_fields:
            return pd.DataFrame(), missing_fields

        df = pd.DataFrame([cleaned_row])
        return df, []

    def predict(self, input_data: Dict[str, Any]) -> Dict[str, Any]:

        df, missing_fields = self.validate_inputs(input_data)

        if missing_fields:
            raise ValueError(
                f"Missing or invalid required input fields: {', '.join(missing_fields)}"
            )

        # Transform inputs using the pre-fitted pipeline
        X_trans = self.preprocessor.transform(df)

        # Model prediction
        pred_raw = self.model.predict(X_trans)[0]
        predicted_class = str(pred_raw)

        # Probabilities
        probabilities = {}
        confidence = 0.0

        if hasattr(self.model, "predict_proba"):
            probs = self.model.predict_proba(X_trans)[0]

            for cls_name, prob in zip(self.classes, probs):
                probabilities[cls_name] = round(float(prob), 4)

            confidence = round(float(max(probs)), 4)

        else:
            probabilities = {predicted_class: 1.0}
            confidence = 1.0

        # Assess applicant-specific key factors
        key_factors = self._evaluate_key_factors(
            df.iloc[0].to_dict(),
            predicted_class
        )

        return {
            "predicted_class": predicted_class,
            "confidence": confidence,
            "probabilities": probabilities,
            "key_factors": key_factors,
            "algorithm": self.algorithm
        }

    def _high_risk_probability(
        self,
        df: pd.DataFrame
    ) -> Optional[float]:
        """
        Calculate model-predicted High Risk probability.

        Only works when the model has a recognized High Risk class.
        """

        if not hasattr(self.model, "predict_proba"):
            return None

        high_risk_labels = {
            "high risk",
            "high_risk",
            "high",
            "default",
            "bad",
            "1",
            "1.0"
        }

        model_classes = [
            str(c).strip().lower()
            for c in self.model.classes_
        ]

        high_risk_indices = [
            i for i, name in enumerate(model_classes)
            if name in high_risk_labels
        ]

        # Do not guess the meaning of unknown class labels
        if len(high_risk_indices) != 1:
            return None

        transformed = self.preprocessor.transform(df)
        probabilities = self.model.predict_proba(transformed)[0]

        return float(probabilities[high_risk_indices[0]])

    def _evaluate_key_factors(
        self,
        row: Dict[str, Any],
        predicted_class: str
    ) -> List[Dict[str, Any]]:

        factors = []

        top_importances = (
            self.feature_importance[:6]
            if self.feature_importance
            else []
        )

        # If training reference values are unavailable,
        # return neutral explanations instead of guessing.
        if not self.reference_values:

            for item in top_importances:
                feat = item["feature"]

                factors.append({
                    "feature": feat,
                    "label": feat.replace("_", " ").title(),
                    "value": row.get(feat),
                    "impact": "neutral",
                    "importance_rank": item.get("rank", 1),
                    "description": item.get("description", "")
                })

            return factors

        # Create baseline applicant using training reference values
        baseline_row = {
            feature: self.reference_values.get(
                feature,
                row.get(feature)
            )
            for feature in self.feature_cols
        }

        baseline_df = pd.DataFrame([baseline_row])

        baseline_probability = self._high_risk_probability(
            baseline_df
        )

        for item in top_importances:

            feat = item["feature"]
            val = row.get(feat)

            # Default to neutral when direction cannot be assessed
            impact = "neutral"

            if (
                baseline_probability is not None
                and feat in self.reference_values
            ):

                # Change only one feature at a time
                comparison_row = baseline_row.copy()
                comparison_row[feat] = val

                comparison_df = pd.DataFrame([comparison_row])

                comparison_probability = self._high_risk_probability(
                    comparison_df
                )

                if comparison_probability is not None:

                    difference = (
                        comparison_probability - baseline_probability
                    )

                    if difference > 0.005:
                        impact = "increases_risk"

                    elif difference < -0.005:
                        impact = "reduces_risk"

            factors.append({
                "feature": feat,
                "label": feat.replace("_", " ").title(),
                "value": val,
                "impact": impact,
                "importance_rank": item.get("rank", 1),
                "description": item.get("description", "")
            })

        return factors
