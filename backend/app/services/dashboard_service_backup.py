from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..models.entities import DatasetRecord, TrainedModelRecord, PredictionRecord

class DashboardService:

    @staticmethod
    def get_dashboard_data(db: Session) -> Dict[str, Any]:
        datasets = db.query(DatasetRecord).all()
        models = db.query(TrainedModelRecord).order_by(
        desc(TrainedModelRecord.f1_macro), desc(TrainedModelRecord.created_at)).all()
        # Latest Model (independent of performance ranking)

        latest_model = db.query(TrainedModelRecord).order_by(desc(TrainedModelRecord.created_at)).first()

        # Filter models with valid evaluation and sample information
        valid_models = []

        for model in models:
            metrics = model.get_metrics() or {}

            total_samples = metrics.get("total_samples")
            train_samples = metrics.get("train_samples")
            test_samples = metrics.get("test_samples")

            scores = [
                model.accuracy,
                model.precision_macro,
                model.recall_macro,
                model.f1_macro
            ]

            valid_samples = (
                isinstance(total_samples, (int, float)) and total_samples > 0
                and isinstance(train_samples, (int, float)) and train_samples > 0
                and isinstance(test_samples, (int, float)) and test_samples > 0
                and train_samples + test_samples == total_samples
            )

            valid_scores = all(
                score is not None and 0 <= score <= 1
                for score in scores
            )

            if valid_samples and valid_scores:
                valid_models.append(model)
        
        predictions = db.query(PredictionRecord).order_by(desc(PredictionRecord.created_at)).all()

        total_datasets = len(datasets)
        total_records = sum(d.row_count for d in datasets)
        total_models = len(models)
        total_predictions = len(predictions)

        # Risk distribution from predictions (or fallback to dataset classes if no predictions yet)
        low_count = 0
        med_count = 0
        high_count = 0

        for p in predictions:
            pred_class = p.predicted_class.lower()
            if "low" in pred_class or "good" in pred_class:
                low_count += 1
            elif "medium" in pred_class or "moderate" in pred_class:
                med_count += 1
            elif "high" in pred_class or "bad" in pred_class or "default" in pred_class:
                high_count += 1

        # If no predictions yet, extract from dataset class distributions
        if total_predictions == 0 and datasets:
            for d in datasets:
                dist = d.get_class_distribution()
                for k, v in dist.items():
                    k_lower = str(k).lower()
                    if "low" in k_lower or "good" in k_lower or k_lower == "1":
                        low_count += v
                    elif "medium" in k_lower or "moderate" in k_lower:
                        med_count += v
                    elif "high" in k_lower or "bad" in k_lower or k_lower in ["2", "default"]:
                        high_count += v

        total_risk_evaluated = low_count + med_count + high_count
        percentages = {
            "Low Risk": round((low_count / max(1, total_risk_evaluated)) * 100, 1),
            "Medium Risk": round((med_count / max(1, total_risk_evaluated)) * 100, 1),
            "High Risk": round((high_count / max(1, total_risk_evaluated)) * 100, 1)
        }

        # Best Model
        best_model = valid_models[0] if valid_models else None
        best_name = best_model.name if best_model else "No model trained yet"
        best_algo = best_model.algorithm if best_model else "None"
        best_acc = round(best_model.accuracy * 100, 2) if best_model else 0.0
        best_prec = round(best_model.precision_macro * 100, 2) if best_model else 0.0
        best_rec = round(best_model.recall_macro * 100, 2) if best_model else 0.0
        best_f1 = round(best_model.f1_macro * 100, 2) if best_model else 0.0

        # Best Model Validation Details
        best_metrics = best_model.get_metrics() if best_model else {}

        best_total_samples = best_metrics.get("total_samples")
        best_train_samples = best_metrics.get("train_samples")
        best_test_samples = best_metrics.get("test_samples")
        # Latest Model Validation Details
        latest_metrics = latest_model.get_metrics() if latest_model else {}

        latest_model_name = latest_model.name if latest_model else None
        latest_model_algorithm = latest_model.algorithm if latest_model else None
        latest_total_samples = latest_metrics.get("total_samples")
        latest_train_samples = latest_metrics.get("train_samples")
        latest_test_samples = latest_metrics.get("test_samples")

        latest_accuracy = round(latest_model.accuracy * 100, 2) if latest_model else 0.0

        latest_precision = round(latest_model.precision_macro * 100, 2) if latest_model else 0.0

        latest_recall = round(latest_model.recall_macro * 100, 2) if latest_model else 0.0

        latest_f1 = round(latest_model.f1_macro * 100, 2) if latest_model else 0.0
        # Risk Pie Chart
        risk_pie_chart = [
            {"name": "Low Risk", "value": low_count, "color": "#10B981"},
            {"name": "Medium Risk", "value": med_count, "color": "#F59E0B"},
            {"name": "High Risk", "value": high_count, "color": "#EF4444"},
        ]

        # Model Comparison Bar Chart
        model_comparison = []
        for m in models[:4]:
            model_comparison.append({
                "model_name": m.name,
                "algorithm": m.algorithm,
                "Accuracy": round(m.accuracy * 100, 1),
                "Precision": round(m.precision_macro * 100, 1),
                "Recall": round(m.recall_macro * 100, 1),
                "F1_Score": round(m.f1_macro * 100, 1),
            })

        # Recent Predictions list (up to 5)
        recent_preds = []
        for p in predictions[:5]:
            recent_preds.append({
                "id": p.id,
                "reference_id": p.reference_id,
                "applicant_name": p.applicant_name,
                "model_name": p.model_name,
                "predicted_class": p.predicted_class,
                "confidence": round(p.confidence * 100, 1),
                "created_at": p.created_at.strftime("%b %d, %H:%M")
            })

        # Top features aggregate across models
        top_features = []
        if best_model:
            top_features = best_model.get_feature_importance()[:6]

        return {
            "total_datasets": total_datasets,
            "total_records": total_records,
            "total_models": total_models,
            "total_predictions": total_predictions,
            "low_risk_count": low_count,
            "medium_risk_count": med_count,
            "high_risk_count": high_count,
            "risk_distribution_percentages": percentages,
            "best_model_name": best_name,
            "best_model_algorithm": best_algo,
            "best_accuracy": best_acc,
            "best_precision": best_prec,
            "best_recall": best_rec,
            "best_f1": best_f1,
            "best_total_samples": best_total_samples,
            "best_train_samples": best_train_samples,
            "best_test_samples": best_test_samples,
            "latest_accuracy": latest_accuracy,
            "latest_precision": latest_precision,
            "latest_recall": latest_recall,
            "latest_f1": latest_f1,
            "latest_model_name": latest_model_name,
            "latest_model_algorithm": latest_model_algorithm,
            "latest_total_samples": latest_total_samples,
            "latest_train_samples": latest_train_samples,
            "latest_test_samples": latest_test_samples, 
            "risk_pie_chart": risk_pie_chart,
            "model_comparison_bar_chart": model_comparison,
            "recent_predictions": recent_preds,
            "top_features_aggregate": top_features
        }
