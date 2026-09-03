"""Dispute management endpoints for challenging detection results."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import Dispute, Detection, User
from utils import get_current_user_id

logger = logging.getLogger(__name__)

disputes_bp = APIRouter(prefix="/api/disputes", tags=["disputes"])


class DisputeCreate(BaseModel):
    detection_id: int
    reason: str
    description: Optional[str] = None
    suggested_label: Optional[str] = None
    evidence_url: Optional[str] = None


class DisputeReview(BaseModel):
    status: str
    review_notes: Optional[str] = None


@disputes_bp.post("/")
def create_dispute(
    data: DisputeCreate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new dispute for a detection result."""
    valid_reasons = [
        "wrong_prediction",
        "unfairly_flagged",
        "missed_deepfake",
        "other",
    ]
    if data.reason not in valid_reasons:
        raise HTTPException(
            status_code=400,
            detail={"error": f"Invalid reason. Must be one of: {', '.join(valid_reasons)}"},
        )

    if data.suggested_label and data.suggested_label not in ("real", "fake"):
        raise HTTPException(
            status_code=400,
            detail={"error": "suggested_label must be 'real' or 'fake'"},
        )

    detection = db.query(Detection).filter(Detection.id == data.detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    if detection.user_id and detection.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={"error": "You can only dispute your own detections"},
        )

    existing = db.query(Dispute).filter(
        Dispute.detection_id == data.detection_id,
        Dispute.user_id == user_id,
        Dispute.status.in_(["pending", "under_review"]),
    ).first()

    if existing:
        existing.reason = data.reason
        existing.description = data.description
        existing.suggested_label = data.suggested_label
        existing.evidence_url = data.evidence_url
        db.commit()
        db.refresh(existing)
        return existing.to_dict()

    dispute = Dispute(
        detection_id=data.detection_id,
        user_id=user_id,
        reason=data.reason,
        description=data.description,
        suggested_label=data.suggested_label,
        evidence_url=data.evidence_url,
    )
    db.add(dispute)
    db.commit()
    db.refresh(dispute)
    return dispute.to_dict()


@disputes_bp.get("/")
def list_disputes(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    status: Optional[str] = Query(None, pattern="^(pending|under_review|resolved|rejected)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List disputes submitted by the current user."""
    user = db.query(User).filter(User.id == user_id).first()
    query = db.query(Dispute)

    if user and user.is_admin:
        # Admins see all disputes
        pass
    else:
        query = query.filter(Dispute.user_id == user_id)

    if status:
        query = query.filter(Dispute.status == status)

    total = query.count()
    items = (
        query.order_by(Dispute.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "items": [d.to_dict() for d in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@disputes_bp.get("/{dispute_id}")
def get_dispute(
    dispute_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get details of a specific dispute."""
    user = db.query(User).filter(User.id == user_id).first()
    dispute = db.query(Dispute).filter(Dispute.id == dispute_id).first()
    if not dispute:
        raise HTTPException(status_code=404, detail={"error": "Dispute not found"})

    if not user.is_admin and dispute.user_id != user_id:
        raise HTTPException(status_code=403, detail={"error": "Access denied"})

    return dispute.to_dict()


@disputes_bp.post("/{dispute_id}/review")
def review_dispute(
    dispute_id: int,
    data: DisputeReview,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Review a dispute (admin only)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_admin:
        raise HTTPException(status_code=403, detail={"error": "Admin access required"})

    if data.status not in ("under_review", "resolved", "rejected"):
        raise HTTPException(
            status_code=400,
            detail={"error": "status must be 'under_review', 'resolved', or 'rejected'"},
        )

    dispute = db.query(Dispute).filter(Dispute.id == dispute_id).first()
    if not dispute:
        raise HTTPException(status_code=404, detail={"error": "Dispute not found"})

    dispute.status = data.status
    dispute.review_notes = data.review_notes
    dispute.reviewer_id = user_id
    if data.status in ("resolved", "rejected"):
        from datetime import datetime
        dispute.resolved_at = datetime.utcnow()

    db.commit()
    db.refresh(dispute)
    return dispute.to_dict()