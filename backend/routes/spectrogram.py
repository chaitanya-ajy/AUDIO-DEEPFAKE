"""Spectrogram and waveform data endpoints for frontend visualization."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Detection, User
from ml.spectrogram import get_spectrogram_payload
from utils import get_current_user_id, get_current_user_id_optional

logger = logging.getLogger(__name__)

spectrogram_bp = APIRouter(prefix="/api/spectrogram", tags=["spectrogram"])


@spectrogram_bp.get("/{detection_id}")
def get_spectrogram(
    detection_id: int,
    user_id: int = Depends(get_current_user_id_optional),
    db: Session = Depends(get_db),
):
    """Get spectrogram and waveform data for a detection."""
    detection = db.query(Detection).filter(Detection.id == detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    # Check access
    if detection.user_id and detection.user_id != user_id:
        is_admin = False
        if user_id:
            user = db.query(User).filter(User.id == user_id).first()
            if user and user.is_admin:
                is_admin = True
        if not is_admin:
            raise HTTPException(status_code=403, detail={"error": "Access denied"})

    payload = get_spectrogram_payload(detection)
    if "error" in payload:
        raise HTTPException(status_code=500, detail=payload)

    if not detection.has_spectrogram:
        detection.has_spectrogram = True
        try:
            db.commit()
        except Exception:
            db.rollback()

    return payload


@spectrogram_bp.post("/regenerate/{detection_id}")
def regenerate_spectrogram(
    detection_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Force regenerate spectrogram for a detection (admin/owner only)."""
    detection = db.query(Detection).filter(Detection.id == detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    # Check if user owns the detection OR is an admin
    if detection.user_id != user_id:
        # Check if user is admin (handle case where user_id might be None)
        if user_id is not None:
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.is_admin:
                raise HTTPException(status_code=403, detail={"error": "Access denied"})
        else:
            # No user_id (unauthenticated) cannot regenerate
            raise HTTPException(status_code=403, detail={"error": "Access denied"})

    # Generate and save spectrogram
    payload = get_spectrogram_payload(detection)
    if "error" in payload:
        raise HTTPException(status_code=500, detail=payload)

    # Update detection record
    detection.has_spectrogram = True
    detection.spectrogram_path = f"spectrograms/{detection_id}.json"
    db.commit()

    return {"success": True, "message": "Spectrogram regenerated", "data": payload}