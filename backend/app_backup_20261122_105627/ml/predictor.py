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

    def validate_inputs(self, input_data: Dict[str, Any]) -> Tuple[pd.DataFrame, List[str]]:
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
            raise ValueError(f"Missing or invalid required input fields: {', '.join(missing_fields)}")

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
        key_factors = self._evaluate_key_factors(df.iloc[0].to_dict(), predicted_class)

        return {
            "predicted_class": predicted_class,
            "confidence": confidence,
            "probabilities": probabilities,
            "key_factors": key_factors,
            "algorithm": self.algorithm
        }

    def _evaluate_key_factors(self, row: Dict[str, Any], predicted_class: str) -> List[Dict[str, Any]]:
        factors = []
        top_importances = self.feature_importance[:6] if self.feature_importance else []

        for item in top_importances:
            feat = item["feature"]
            val = row.get(feat)
            impact = "neutral"

            # Domain risk rules for German Credit & Home Credit attributes
            if feat == "checking_status":
                s = str(val).lower()
                if "<0" in s or "0<=x<200" in s:
                    impact = "increases_risk"
                elif ">=200" in s or "no checking" in s:
                    impact = "reduces_risk"
            elif feat == "duration":
                try:
                    num = float(val)
                    if num > 30:
                        impact = "increases_risk"
                    elif num <= 12:
                        impact = "reduces_risk"
                except Exception:
                    pass
            elif feat == "credit_amount":
                try:
                    num = float(val)
                    if num > 5000:
                        impact = "increases_risk"
                    elif num < 1500:
                        impact = "reduces_risk"
                except Exception:
                    pass
            elif feat == "savings_status":
                s = str(val).lower()
                if "<100" in s or "no known" in s:
                    impact = "increases_risk"
                elif ">=1000" in s or "500<=x<1000" in s:
                    impact = "reduces_risk"
            elif feat == "credit_history":
                s = str(val).lower()
                if "critical" in s or "delayed" in s:
                    impact = "increases_risk"
                elif "paid" in s or "all paid" in s:
                    impact = "reduces_risk"
            elif feat == "EXT_SOURCE_2":
                try:
                    num = float(val)
                    if num < 0.35:
                        impact = "increases_risk"
                    elif num > 0.65:
                        impact = "reduces_risk"
                except Exception:
                    pass
            else:
                impact = "increases_risk" if "high" in predicted_class.lower() else "reduces_risk"

            factors.append({
                "feature": feat,
                "label": feat.replace("_", " ").title(),
                "value": val,
                "impact": impact,
                "importance_rank": item.get("rank", 1),
                "description": item.get("description", "")
            })

        return factors
