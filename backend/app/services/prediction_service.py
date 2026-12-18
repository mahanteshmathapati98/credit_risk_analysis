import os
import json
import uuid
import datetime
import io
import csv
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from ..models.entities import PredictionRecord, TrainedModelRecord
from ..ml.predictor import RiskPredictor
from ..schemas.prediction import PredictRequest

class PredictionService:

    @staticmethod
    def predict(db: Session, req: PredictRequest) -> PredictionRecord:
        model_rec = db.query(TrainedModelRecord).filter(TrainedModelRecord.id == req.model_id).first()
        if not model_rec:
            raise HTTPException(status_code=404, detail=f"Model with ID {req.model_id} not found.")

        if not os.path.exists(model_rec.model_path):
            raise HTTPException(status_code=404, detail="Saved model artifact file not found on server.")

        predictor = RiskPredictor(model_rec.model_path)
        try:
            result = predictor.predict(req.features)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

        created_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        ref_id = f"APP-{created_at.year}-{uuid.uuid4().hex[:6].upper()}"
        applicant_name = req.applicant_name.strip() if req.applicant_name and req.applicant_name.strip() else "Applicant"

        pred_rec = PredictionRecord(
            reference_id=ref_id,
            applicant_name=applicant_name,
            model_id=model_rec.id,
            model_name=model_rec.name,
            applicant_data=json.dumps(req.features),
            predicted_class=result["predicted_class"],
            confidence=result["confidence"],
            probabilities=json.dumps(result["probabilities"]),
            key_factors=json.dumps(result["key_factors"]),
            created_at=created_at
        )

        db.add(pred_rec)
        db.commit()
        db.refresh(pred_rec)
        return pred_rec

    @staticmethod
    def list_predictions(
        db: Session,
        search: Optional[str] = None,
        risk_class: Optional[str] = None,
        model_id: Optional[int] = None,
        limit: int = 100
    ) -> List[PredictionRecord]:
        query = db.query(PredictionRecord)
        if search:
            search_fmt = f"%{search.strip()}%"
            query = query.filter(
                (PredictionRecord.reference_id.ilike(search_fmt)) |
                (PredictionRecord.applicant_name.ilike(search_fmt))
            )
        if risk_class and risk_class != "all":
            query = query.filter(PredictionRecord.predicted_class.ilike(f"%{risk_class}%"))
        if model_id:
            query = query.filter(PredictionRecord.model_id == model_id)

        return query.order_by(desc(PredictionRecord.created_at)).limit(limit).all()

    @staticmethod
    def get_by_id(db: Session, prediction_id: int) -> PredictionRecord:
        record = db.query(PredictionRecord).filter(PredictionRecord.id == prediction_id).first()
        if not record:
            raise HTTPException(status_code=404, detail=f"Prediction with ID {prediction_id} not found.")
        return record

    @staticmethod
    def delete(db: Session, prediction_id: int) -> Dict[str, Any]:
        record = PredictionService.get_by_id(db, prediction_id)
        ref_id = record.reference_id
        db.delete(record)
        db.commit()
        return {"success": True, "message": f"Prediction {ref_id} deleted successfully."}

    @staticmethod
    def export_csv(db: Session) -> StreamingResponse:
        predictions = db.query(PredictionRecord).order_by(desc(PredictionRecord.created_at)).all()
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow([
            "Reference ID", "Applicant Name", "Model Name", "Predicted Risk",
            "Confidence", "Probabilities", "Created At"
        ])

        for p in predictions:
            writer.writerow([
                p.reference_id,
                p.applicant_name,
                p.model_name,
                p.predicted_class,
                f"{p.confidence:.2f}",
                p.probabilities,
                p.created_at.strftime("%Y-%m-%d %H:%M:%S")
            ])

        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=prediction_history_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"}
        )
