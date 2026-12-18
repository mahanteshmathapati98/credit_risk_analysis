import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.utils.class_weight import compute_sample_weight, compute_class_weight

class PreprocessingPipeline:
    """
    Modular preprocessing pipeline preventing data leakage:
    fits transformers ONLY on training data, handles missing values,
    encodes categoricals, scales numericals, and handles class imbalance.
    """
    
    def __init__(
        self,
        numeric_features: List[str],
        categorical_features: List[str],
        imbalance_strategy: str = "none",  # "none", "class_weight", "smote"
        random_state: int = 42
    ):
        self.numeric_features = numeric_features
        self.categorical_features = categorical_features
        self.imbalance_strategy = imbalance_strategy
        self.random_state = random_state
        self.column_transformer: Optional[ColumnTransformer] = None
        self.transformed_feature_names: List[str] = []
        self.class_labels: List[str] = []
        self.class_distribution_info: Dict[str, Any] = {}

    def build_transformer(self) -> ColumnTransformer:
        numeric_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler())
        ])
        
        categorical_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
            ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
        ])
        
        transformers = []
        if self.numeric_features:
            transformers.append(('num', numeric_transformer, self.numeric_features))
        if self.categorical_features:
            transformers.append(('cat', categorical_transformer, self.categorical_features))
            
        return ColumnTransformer(transformers=transformers, remainder='drop')

    def analyze_imbalance(self, y: pd.Series) -> Dict[str, Any]:
        counts = y.value_counts().to_dict()
        total = len(y)
        proportions = {str(k): round((v / total) * 100, 2) for k, v in counts.items()}
        
        sorted_counts = sorted(counts.items(), key=lambda x: x[1])
        minority_class = str(sorted_counts[0][0]) if sorted_counts else None
        majority_class = str(sorted_counts[-1][0]) if sorted_counts else None
        imbalance_ratio = round(sorted_counts[-1][1] / max(1, sorted_counts[0][1]), 2) if len(sorted_counts) > 1 else 1.0
        
        is_imbalanced = imbalance_ratio > 1.5
        
        return {
            "total_samples": total,
            "class_counts": {str(k): int(v) for k, v in counts.items()},
            "class_percentages": proportions,
            "minority_class": minority_class,
            "majority_class": majority_class,
            "imbalance_ratio": f"{imbalance_ratio}:1",
            "is_imbalanced": is_imbalanced,
            "notes": (
                f"Class distribution exhibits an imbalance ratio of {imbalance_ratio}:1. "
                f"Minority class '{minority_class}' accounts for {proportions.get(minority_class, 0)}% of data."
                if is_imbalanced else "Dataset classes are relatively balanced."
            )
        }

    def fit_transform(self, X_train: pd.DataFrame, y_train: pd.Series) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        """
        Fit transformers strictly on X_train.
        Applies class balancing (SMOTE or sample weights) ONLY to training data.
        """
        self.column_transformer = self.build_transformer()
        X_train_trans = self.column_transformer.fit_transform(X_train)
        
        # Extract transformed feature names
        feature_names = []
        if self.numeric_features:
            feature_names.extend(self.numeric_features)
        if self.categorical_features:
            cat_encoder = self.column_transformer.named_transformers_['cat'].named_steps['onehot']
            cat_names = cat_encoder.get_feature_names_out(self.categorical_features).tolist()
            feature_names.extend(cat_names)
            
        self.transformed_feature_names = feature_names
        self.class_labels = sorted(y_train.unique().astype(str).tolist())
        self.class_distribution_info = self.analyze_imbalance(y_train)
        
        y_train_arr = y_train.values
        sample_weights = None
        
        # Handle Imbalance
        if self.imbalance_strategy == "smote":
            try:
                from imblearn.over_sampling import SMOTE
                # Check smallest class count
                min_count = min(pd.Series(y_train_arr).value_counts().values)
                k_neighbors = min(5, max(1, min_count - 1))
                if min_count > 1:
                    smote = SMOTE(k_neighbors=k_neighbors, random_state=self.random_state)
                    X_train_trans, y_train_arr = smote.fit_resample(X_train_trans, y_train_arr)
            except Exception as e:
                # Fallback to sample weights if SMOTE fails
                sample_weights = compute_sample_weight('balanced', y_train_arr)
        elif self.imbalance_strategy == "class_weight":
            sample_weights = compute_sample_weight('balanced', y_train_arr)
            
        return X_train_trans, y_train_arr, sample_weights

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        if self.column_transformer is None:
            raise ValueError("PreprocessingPipeline is not fitted yet.")
        return self.column_transformer.transform(X)
