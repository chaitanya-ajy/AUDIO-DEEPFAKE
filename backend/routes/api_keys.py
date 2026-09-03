"""API key management endpoints for programmatic access."""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from models import APIKey, User
from utils import get_current_user_id

logger = logging.getLogger(__name__)

api_keys_bp = APIRouter(prefix="/api/api-keys", tags=["api-keys"])


class APIKeyCreate(BaseModel):
    name: str
    permissions: Optional[list] = None
    expires_days: Optional[int] = None


class APIKeyRevoke(BaseModel):
    key_id: str


@api_keys_bp.post("/")
def create_api_key(
    data: APIKeyCreate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new API key for the current user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    # Generate API key
    key_prefix = "sk_"
    key_id = f"{key_prefix}{secrets.token_urlsafe(32)}"

    # Hash the key prefix for storage
    key_hash = hashlib.sha256(key_id.encode()).hexdigest()

    expires_at = None
    if data.expires_days:
        expires_at = datetime.utcnow() + timedelta(days=data.expires_days)
    elif Config.API_KEY_EXPIRE_DAYS:
        expires_at = datetime.utcnow() + timedelta(days=Config.API_KEY_EXPIRE_DAYS)

    api_key = APIKey(
        user_id=user_id,
        name=data.name,
        key_id=key_id,
        key_hash=key_hash,
        key_prefix=key_prefix,
        permissions=data.permissions or ["detect:read"],
        rate_limit=Config.RATE_LIMIT_DETECT_REQUESTS,
        expires_at=expires_at,
    )
    db.add(api_key)
    db.commit()
    db.refresh(api_key)

    return {
        "id": api_key.id,
        "name": api_key.name,
        "key_id": api_key.key_id,
        "key_prefix": api_key.key_prefix,
        "permissions": api_key.permissions,
        "rate_limit": api_key.rate_limit,
        "is_active": api_key.is_active,
        "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None,
        "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
    }


@api_keys_bp.get("/")
def list_api_keys(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List all API keys for the current user."""
    keys = db.query(APIKey).filter(APIKey.user_id == user_id).all()
    return {
        "items": [
            {
                "id": k.id,
                "name": k.name,
                "key_id": k.key_id,
                "key_prefix": k.key_prefix,
                "permissions": k.permissions,
                "rate_limit": k.rate_limit,
                "is_active": k.is_active,
                "expires_at": k.expires_at.isoformat() if k.expires_at else None,
                "created_at": k.created_at.isoformat() if k.created_at else None,
            }
            for k in keys
        ],
        "total": len(keys),
    }


@api_keys_bp.delete("/{key_id}")
def revoke_api_key(
    key_id: str,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Revoke an API key."""
    api_key = db.query(APIKey).filter(APIKey.key_id == key_id).first()
    if not api_key:
        raise HTTPException(status_code=404, detail={"error": "API key not found"})

    if api_key.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={"error": "You can only revoke your own API keys"},
        )

    api_key.is_active = False
    db.commit()
    return {"success": True, "message": f"API key {key_id} revoked"}


@api_keys_bp.get("/{key_id}/test")
def test_api_key(
    key_id: str,
    db: Session = Depends(get_db),
):
    """Test an API key."""
    api_key = db.query(APIKey).filter(APIKey.key_id == key_id).first()
    if not api_key or not api_key.is_active:
        raise HTTPException(status_code=404, detail={"error": "API key not found or inactive"})

    return {
        "valid": True,
        "key_name": api_key.name,
        "permissions": api_key.permissions,
        "rate_limit": api_key.rate_limit,
    }