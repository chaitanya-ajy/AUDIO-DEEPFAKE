"""Feedback endpoints for users to rate and dispute predictions."""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import Feedback, Detection
from utils import get_current_user_id

logger = logging.getLogger(__name__)

feedback_bp = APIRouter(prefix="/api/feedback", tags=["feedback"])


class FeedbackCreate(BaseModel):
    detection_id: int
    is_correct: bool
    correct_label: Optional[str] = None
    comment: Optional[str] = None
    agreement_type: str = "rating"


@feedback_bp.post("/")
def submit_feedback(
    data: FeedbackCreate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    if data.agreement_type not in ("rating", "dispute", "training_data"):
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid agreement_type"},
        )

    correct_label = data.correct_label.strip().lower() if (data.correct_label and isinstance(data.correct_label, str) and data.correct_label.strip()) else None

    if correct_label and correct_label not in ("real", "fake"):
        raise HTTPException(
            status_code=400,
            detail={"error": "correct_label must be 'real' or 'fake'"},
        )

    detection = db.query(Detection).filter(Detection.id == data.detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    if detection.user_id is None:
        detection.user_id = user_id
        db.commit()

    if not data.is_correct and not correct_label:
        correct_label = "real" if detection.prediction == "fake" else "fake"

    # Check if user already submitted feedback for this detection
    existing = db.query(Feedback).filter(
        Feedback.detection_id == data.detection_id,
        Feedback.user_id == user_id,
    ).first()

    if existing:
        existing.is_correct = data.is_correct
        existing.correct_label = correct_label
        existing.comment = data.comment
        existing.agreement_type = data.agreement_type
        existing.created_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing.to_dict()

    feedback = Feedback(
        detection_id=data.detection_id,
        user_id=user_id,
        is_correct=data.is_correct,
        correct_label=correct_label,
        comment=data.comment,
        agreement_type=data.agreement_type,
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback.to_dict()


@feedback_bp.get("/detection/{detection_id}")
def get_feedback_for_detection(
    detection_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get all feedback entries for a specific detection."""
    detection = db.query(Detection).filter(Detection.id == detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    feedback_list = db.query(Feedback).filter(
        Feedback.detection_id == detection_id,
    ).all()

    summary = {
        "total": len(feedback_list),
        "agreements": sum(1 for f in feedback_list if f.is_correct),
        "disagreements": sum(1 for f in feedback_list if not f.is_correct),
    }

    return {
        "summary": summary,
        "items": [f.to_dict() for f in feedback_list],
    }


@feedback_bp.get("/user")
def list_user_feedback(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List all feedback submitted by the current user."""
    total = db.query(Feedback).filter(Feedback.user_id == user_id).count()
    items = (
        db.query(Feedback)
        .filter(Feedback.user_id == user_id)
        .order_by(Feedback.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [f.to_dict() for f in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@feedback_bp.get("/stats")
def feedback_stats(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get feedback statistics for the current user."""
    total = db.query(Feedback).filter(Feedback.user_id == user_id).count()
    agreements = db.query(Feedback).filter(
        Feedback.user_id == user_id,
        Feedback.is_correct == True,
    ).count()
    disagreements = db.query(Feedback).filter(
        Feedback.user_id == user_id,
        Feedback.is_correct == False,
    ).count()
    return {
        "total_feedback": total,
        "agreements": agreements,
        "disagreements": disagreements,
        "agreement_rate": round(agreements / total * 100, 1) if total else 0,
    }