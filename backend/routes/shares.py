"""Shareable link endpoints for public detection results."""

import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from models import Detection, Share
from utils import get_current_user_id

logger = logging.getLogger(__name__)

shares_bp = APIRouter(prefix="/api/shares", tags=["shares"])


class ShareCreate(BaseModel):
    detection_id: int
    title: Optional[str] = None
    is_public: bool = True
    include_audio: bool = False
    expires_days: Optional[int] = None


def _generate_share_id() -> str:
    """Generate a cryptographically random share ID."""
    return secrets.token_urlsafe(Config.SHARE_ID_LENGTH // 2)[:Config.SHARE_ID_LENGTH]


@shares_bp.post("/")
def create_share(
    data: ShareCreate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new shareable link for a detection."""
    detection = db.query(Detection).filter(Detection.id == data.detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    if detection.user_id and detection.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={"error": "You can only share your own detections"},
        )

    expires_at = None
    if data.expires_days:
        expires_at = datetime.utcnow() + timedelta(days=data.expires_days)
    elif Config.SHARE_EXPIRE_DAYS:
        expires_at = datetime.utcnow() + timedelta(days=Config.SHARE_EXPIRE_DAYS)

    share = Share(
        detection_id=data.detection_id,
        user_id=user_id,
        share_id=_generate_share_id(),
        title=data.title,
        is_public=data.is_public,
        include_audio=data.include_audio,
        expires_at=expires_at,
    )
    db.add(share)
    db.commit()
    db.refresh(share)

    return {
        **share.to_dict(),
        "share_url": f"/shared/{share.share_id}",
    }


@shares_bp.get("/")
def list_shares(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    is_active: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List all shares created by the current user."""
    query = db.query(Share).filter(Share.user_id == user_id)
    if is_active is not None:
        query = query.filter(Share.is_active == is_active)

    total = query.count()
    items = (
        query.order_by(Share.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "items": [
            {**s.to_dict(), "share_url": f"/shared/{s.share_id}"}
            for s in items
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@shares_bp.delete("/{share_id}")
def delete_share(
    share_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Deactivate a share (soft delete)."""
    share = db.query(Share).filter(
        Share.id == share_id,
        Share.user_id == user_id,
    ).first()

    if not share:
        raise HTTPException(status_code=404, detail={"error": "Share not found"})

    share.is_active = False
    db.commit()
    return {"success": True, "message": "Share deactivated"}


# Public endpoint (no auth required)
public_bp = APIRouter(prefix="/api/public", tags=["public"])


@public_bp.get("/shared/{share_id}")
def get_shared_result(
    share_id: str,
    db: Session = Depends(get_db),
):
    """Access a public shared detection result."""
    share = db.query(Share).filter(
        Share.share_id == share_id,
        Share.is_active == True,
    ).first()

    if not share:
        raise HTTPException(status_code=404, detail={"error": "Share not found or expired"})

    if share.expires_at and share.expires_at < datetime.utcnow():
        share.is_active = False
        db.commit()
        raise HTTPException(status_code=410, detail={"error": "This share has expired"})

    if not share.is_public:
        raise HTTPException(status_code=403, detail={"error": "This share is private"})

    # Increment view count
    share.view_count += 1
    db.commit()

    detection = db.query(Detection).filter(Detection.id == share.detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail={"error": "Detection not found"})

    result = detection.to_dict()
    result["share_info"] = {
        "title": share.title,
        "view_count": share.view_count,
        "created_at": share.created_at.isoformat() if share.created_at else None,
        "include_audio": share.include_audio,
    }

    # If audio is not included, remove the upload path
    if not share.include_audio:
        result.pop("upload_path", None)

    return result