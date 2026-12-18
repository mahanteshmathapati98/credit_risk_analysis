import os
import joblib
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score, roc_curve
)
from sklearn.preprocessing import label_binarize
from .preprocessor import PreprocessingPipeline

FEATURE_EXPLANATIONS = {
    "duration": "Loan Duration: Longer repayment periods increase exposure to borrower financial disruption.",
    "credit_amount": "Credit Amount: Higher principal amounts elevate default loss severity.",
    "checking_status": "Checking Account Status: Current liquid checking balance is a prime liquidity indicator.",
    "savings_status": "Savings Reserve: Liquid savings act as a financial buffer during emergencies.",
    "age": "Borrower Age: Correlated with career maturity, earning stability, and wealth accumulation.",
    "credit_history": "Credit History: Past repayment discipline is historically the strongest risk predictor.",
    "employment": "Employment Duration: Job stability significantly reduces likelihood of sudden income disruption.",
    "installment_commitment": "Installment Rate (% Income): High debt service relative to income strains borrower cash flow.",
    "housing": "Housing Ownership: Home ownership indicates asset backing and residential stability.",
    "purpose": "Loan Purpose: Different expenditure categories exhibit distinct default risk profiles.",
    "existing_credits": "Existing Credit Lines: Multiple active obligations heighten total debt burden.",
    "property_magnitude": "Collateral / Property: Tangible assets provide liquidation recourse upon default.",
    "EXT_SOURCE_2": "External Bureau Score: Consolidated external credit agency risk rating.",
    "AMT_CREDIT": "Total Credit Requested: Sizing of exposure relative to applicant asset base.",
    "AMT_INCOME_TOTAL": "Annual Income: Primary cash flow capacity supporting regular amortization.",
    "DAYS_BIRTH": "Applicant Age (Days): Life-stage stability indicator.",
    "DAYS_EMPLOYED": "Tenure at Employer: Continuity of current professional income stream."
}

class ModelTrainingPipeline:
    def __init__(
        self,
        algorithm: str,
        hyperparameters: Dict[str, Any],
        imbalance_strategy: str = "none",
        test_size: float = 0.2,
        random_state: int = 42
    ):
        self.algorithm = algorithm
        self.hyperparameters = hyperparameters
        self.imbalance_strategy = imbalance_strategy
        self.test_size = test_size
        self.random_state = random_state
        self.preprocessor: Optional[PreprocessingPipeline] = None
        self.model: Any = None
        self.classes_: List[str] = []
        self.feature_importance_list: List[Dict[str, Any]] = []

    def _instantiate_model(self):
        n_estimators = int(self.hyperparameters.get("n_estimators", 100))
        max_depth = self.hyperparameters.get("max_depth")
        if max_depth is not None:
            max_depth = int(max_depth)
        min_samples_split = int(self.hyperparameters.get("min_samples_split", 2))

        if self.algorithm == "Random Forest":
            class_weight = "balanced" if self.imbalance_strategy in {"class_weight", "smote"} else None
            return RandomForestClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                min_samples_split=min_samples_split,
                class_weight=class_weight,
                random_state=self.random_state,
                n_jobs=-1
            )
        elif self.algorithm == "Gradient Boosting":
            learning_rate = float(self.hyperparameters.get("learning_rate", 0.1))
            subsample = float(self.hyperparameters.get("subsample", 1.0))
            return GradientBoostingClassifier(
                n_estimators=n_estimators,
                learning_rate=learning_rate,
                max_depth=max_depth if max_depth is not None else 3,
                min_samples_split=min_samples_split,
                subsample=subsample,
                random_state=self.random_state
            )
        else:
            raise ValueError(f"Unsupported algorithm: {self.algorithm}")

    def train_and_evaluate(
        self,
        df: pd.DataFrame,
        feature_cols: List[str],
        target_col: str,
        save_path: str
    ) -> Dict[str, Any]:
        X = df[feature_cols].copy()
        y = df[target_col].copy()

        # Identify numerical and categorical features
        numeric_features = X.select_dtypes(include=[np.number]).columns.tolist()
        categorical_features = X.select_dtypes(exclude=[np.number]).columns.tolist()

        # Stratified train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=self.test_size,
            random_state=self.random_state,
            stratify=y if y.nunique() > 1 else None
        )

        # Initialize preprocessor pipeline
        self.preprocessor = PreprocessingPipeline(
            numeric_features=numeric_features,
            categorical_features=categorical_features,
            imbalance_strategy=self.imbalance_strategy,
            random_state=self.random_state
        )
                # Store training-data reference values for prediction explanations
        reference_values = {}

        for col in feature_cols:
            if col in numeric_features:
                value = X_train[col].replace([np.inf, -np.inf], np.nan).median()
            else:
                modes = X_train[col].dropna().astype(str).mode()
                value = modes.iloc[0] if not modes.empty else "missing"

            if pd.isna(value):
                value = 0 if col in numeric_features else "missing"

            reference_values[col] = value.item() if isinstance(value, np.generic) else value
        # Fit preprocessor strictly on training data
        X_train_trans, y_train_res, sample_weights = self.preprocessor.fit_transform(X_train, y_train)
        X_test_trans = self.preprocessor.transform(X_test)

        self.model = self._instantiate_model()

        # Fit model
        if self.algorithm == "Gradient Boosting" and sample_weights is not None:
            self.model.fit(X_train_trans, y_train_res, sample_weight=sample_weights)
        else:
            self.model.fit(X_train_trans, y_train_res)

        self.classes_ = [str(c) for c in self.model.classes_]

        # Predictions on holdout test set
        y_pred = self.model.predict(X_test_trans)
        y_pred_proba = self.model.predict_proba(X_test_trans) if hasattr(self.model, "predict_proba") else None

        # Calculate metrics
        y_test_str = y_test.astype(str).values
        y_pred_str = pd.Series(y_pred).astype(str).values

        acc = float(accuracy_score(y_test_str, y_pred_str))
        prec_macro = float(precision_score(y_test_str, y_pred_str, average='macro', zero_division=0))
        rec_macro = float(recall_score(y_test_str, y_pred_str, average='macro', zero_division=0))
        f1_mac = float(f1_score(y_test_str, y_pred_str, average='macro', zero_division=0))

        prec_weighted = float(precision_score(y_test_str, y_pred_str, average='weighted', zero_division=0))
        rec_weighted = float(recall_score(y_test_str, y_pred_str, average='weighted', zero_division=0))
        f1_weight = float(f1_score(y_test_str, y_pred_str, average='weighted', zero_division=0))

        # Confusion matrix
        cm = confusion_matrix(y_test_str, y_pred_str, labels=self.classes_)
        cm_list = [[int(cell) for cell in row] for row in cm]

        # Per-class metrics
        per_class_metrics = {}
        report_dict = classification_report(y_test_str, y_pred_str, labels=self.classes_, output_dict=True, zero_division=0)
        for cls_name in self.classes_:
            if cls_name in report_dict:
                per_class_metrics[cls_name] = {
                    "precision": round(float(report_dict[cls_name]["precision"]), 4),
                    "recall": round(float(report_dict[cls_name]["recall"]), 4),
                    "f1_score": round(float(report_dict[cls_name]["f1-score"]), 4),
                    "support": int(report_dict[cls_name]["support"])
                }

        raw_report = classification_report(y_test_str, y_pred_str, labels=self.classes_, zero_division=0)

        # ROC-AUC calculation
        roc_auc_val = None
        roc_curve_data = None
        if y_pred_proba is not None:
            try:
                if len(self.classes_) == 2:
                    pos_idx = 1
                    y_test_binary = (y_test_str == self.classes_[1]).astype(int)
                    roc_auc_val = round(float(roc_auc_score(y_test_binary, y_pred_proba[:, pos_idx])), 4)
                    fpr, tpr, _ = roc_curve(y_test_binary, y_pred_proba[:, pos_idx])
                    roc_curve_data = {
                        "type": "binary",
                        "fpr": [round(float(x), 4) for x in fpr[::max(1, len(fpr)//50)]],
                        "tpr": [round(float(x), 4) for x in tpr[::max(1, len(tpr)//50)]],
                        "auc": roc_auc_val
                    }
                elif len(self.classes_) > 2:
                    y_test_bin = label_binarize(y_test_str, classes=self.classes_)
                    roc_auc_val = round(float(roc_auc_score(y_test_bin, y_pred_proba, multi_class="ovr", average="macro")), 4)
                    curves = {}
                    for i, cls in enumerate(self.classes_):
                        fpr_i, tpr_i, _ = roc_curve(y_test_bin[:, i], y_pred_proba[:, i])
                        curves[cls] = {
                            "fpr": [round(float(x), 4) for x in fpr_i[::max(1, len(fpr_i)//30)]],
                            "tpr": [round(float(x), 4) for x in tpr_i[::max(1, len(tpr_i)//30)]],
                            "auc": round(float(roc_auc_score(y_test_bin[:, i], y_pred_proba[:, i])), 4)
                        }
                    roc_curve_data = {"type": "multiclass", "curves": curves, "auc": roc_auc_val}
            except Exception as e:
                roc_auc_val = None

        # Fold-specific preprocessing and resampling: fit imputers, encoders,
        # scalers and oversampling independently inside each CV training fold.
        cv_mean = None
        cv_std = None
        cv_n_splits = None
        try:
            original_counts = y_train.value_counts()
            smallest_class = int(original_counts.min()) if not original_counts.empty else 0
            n_splits = min(5, smallest_class)
            if n_splits >= 2:
                cv_n_splits = n_splits
                splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=self.random_state)
                fold_scores = []
                for fold_train_idx, fold_valid_idx in splitter.split(X_train, y_train):
                    X_fold_train = X_train.iloc[fold_train_idx].copy()
                    X_fold_valid = X_train.iloc[fold_valid_idx].copy()
                    y_fold_train = y_train.iloc[fold_train_idx].copy()
                    y_fold_valid = y_train.iloc[fold_valid_idx].copy()

                    fold_preprocessor = PreprocessingPipeline(
                        numeric_features=numeric_features,
                        categorical_features=categorical_features,
                        imbalance_strategy=self.imbalance_strategy,
                        random_state=self.random_state,
                    )
                    X_fold_train_trans, y_fold_balanced, fold_weights = fold_preprocessor.fit_transform(
                        X_fold_train, y_fold_train
                    )
                    X_fold_valid_trans = fold_preprocessor.transform(X_fold_valid)
                    fold_model = self._instantiate_model()
                    if self.algorithm == "Gradient Boosting" and fold_weights is not None:
                        fold_model.fit(X_fold_train_trans, y_fold_balanced, sample_weight=fold_weights)
                    else:
                        fold_model.fit(X_fold_train_trans, y_fold_balanced)
                    fold_scores.append(float(fold_model.score(X_fold_valid_trans, y_fold_valid)))

                if fold_scores:
                    cv_mean = round(float(np.mean(fold_scores)), 4)
                    cv_std = round(float(np.std(fold_scores)), 4)
        except Exception:
            # CV is supplementary. Holdout metrics remain available even when
            # a fold is too small for the selected balancing configuration.
            cv_mean = None
            cv_std = None

        # Feature Importance computation
        feature_importance_list = self._compute_feature_importance(feature_cols)

        # Serialize complete pipeline artifact
        artifact = {
            "model": self.model,
            "preprocessor": self.preprocessor,
            "algorithm": self.algorithm,
            "feature_cols": feature_cols,
            "target_col": target_col,
            "classes": self.classes_,
            "hyperparameters": self.hyperparameters,
            "numeric_features": numeric_features,
            "categorical_features": categorical_features,
            "feature_importance": feature_importance_list,
            "reference_values": reference_values
        }
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        joblib.dump(artifact, save_path)

        evaluation_data = {
            "total_samples": int(len(X)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "accuracy": round(acc, 4),
            "precision_macro": round(prec_macro, 4),
            "recall_macro": round(rec_macro, 4),
            "f1_macro": round(f1_mac, 4),
            "precision_weighted": round(prec_weighted, 4),
            "recall_weighted": round(rec_weighted, 4),
            "f1_weighted": round(f1_weight, 4),
            "confusion_matrix": cm_list,
            "classes": self.classes_,
            "per_class_metrics": per_class_metrics,
            "classification_report_raw": raw_report,
            "roc_auc": roc_auc_val,
            "roc_curve": roc_curve_data,
            "cv_mean_accuracy": cv_mean,
            "cv_std_accuracy": cv_std,
            "cv_n_splits": cv_n_splits,
            "imbalance_summary": self.preprocessor.class_distribution_info
        }

        return {
            "evaluation": evaluation_data,
            "feature_importance": feature_importance_list,
            
        }

    def _compute_feature_importance(self, original_features: List[str]) -> List[Dict[str, Any]]:
        if not hasattr(self.model, "feature_importances_"):
            return []

        raw_importances = self.model.feature_importances_
        transformed_names = self.preprocessor.transformed_feature_names

        # Map importances back to original features
        feature_agg: Dict[str, float] = {feat: 0.0 for feat in original_features}
        
        for name, imp in zip(transformed_names, raw_importances):
            matched_feature = None
            if name.startswith("num__"):
                candidate = name[len("num__"):]
                if candidate in feature_agg:
                    matched_feature = candidate
            elif name.startswith("cat__"):
                candidate = name[len("cat__"):]
                # One-hot output names begin with the source column plus an
                # underscore. Longest-first avoids e.g. 'age' matching 'age_band'.
                for original in sorted(original_features, key=len, reverse=True):
                    if candidate == original or candidate.startswith(f"{original}_"):
                        matched_feature = original
                        break
            if matched_feature is not None:
                feature_agg[matched_feature] += float(imp)

        total_imp = sum(feature_agg.values()) if sum(feature_agg.values()) > 0 else 1.0
        sorted_features = sorted(feature_agg.items(), key=lambda x: x[1], reverse=True)

        result = []
        for rank, (feat, imp) in enumerate(sorted_features, start=1):
            pct = round((imp / total_imp) * 100, 2)
            desc = FEATURE_EXPLANATIONS.get(feat, f"Statistical influence of {feat} in model risk classification decisions.")
            result.append({
                "feature": feat,
                "importance": round(imp, 4),
                "percentage": pct,
                "rank": rank,
                "description": desc
            })

        return result
