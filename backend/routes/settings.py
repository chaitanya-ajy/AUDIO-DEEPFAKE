"""Account settings endpoints for verification, password reset, and deletion."""

import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from models import User, EmailVerification, PasswordReset
from services.email import (
    send_verification_email,
    send_password_reset_email,
    send_welcome_email,
)
from utils import (
    get_current_user_id,
    get_current_user_id_optional,
    create_access_token,
    get_password_hash,
    verify_password,
)

logger = logging.getLogger(__name__)

settings_bp = APIRouter(prefix="/api/settings", tags=["settings"])


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: str


class UpdateProfile(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None


class UpdatePassword(BaseModel):
    current_password: str
    new_password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class DeleteAccountRequest(BaseModel):
    password: str


@settings_bp.get("/me")
def get_profile(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get current user's profile."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})
    return user.to_dict()


@settings_bp.put("/me")
def update_profile(
    data: UpdateProfile,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update profile information (name, email)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    if data.name:
        user.name = data.name

    if data.email:
        # Check if email already exists
        existing = db.query(User).filter(User.email == data.email).first()
        if existing and existing.id != user_id:
            raise HTTPException(
                status_code=409,
                detail={"error": "Email already in use"},
            )
        user.email = data.email.lower()
        user.email_verified = False  # Require re-verification

    db.commit()
    db.refresh(user)
    return user.to_dict()


@settings_bp.put("/password")
def change_password(
    data: UpdatePassword,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Change the current user's password."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(
            status_code=400,
            detail={"error": "Current password is incorrect"},
        )

    if len(data.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail={"error": "New password must be at least 8 characters"},
        )

    user.password_hash = get_password_hash(data.new_password)
    db.commit()
    return {"success": True, "message": "Password updated successfully"}


@settings_bp.post("/verify-email")
def verify_email(
    data: VerifyEmailRequest,
    db: Session = Depends(get_db),
):
    """Verify email address with token."""
    token_record = (
        db.query(EmailVerification)
        .filter(EmailVerification.token == data.token)
        .first()
    )

    if not token_record:
        raise HTTPException(
            status_code=404,
            detail={"error": "Invalid or expired verification token"},
        )

    if token_record.used:
        raise HTTPException(
            status_code=400,
            detail={"error": "Verification token already used"},
        )

    if token_record.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail={"error": "Verification token has expired"},
        )

    user = db.query(User).filter(User.id == token_record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    user.email_verified = True
    token_record.used = True
    db.commit()

    return {
        "success": True,
        "message": "Email verified successfully",
        "user": user.to_dict(),
    }


@settings_bp.post("/resend-verification")
def resend_verification_email(
    data: ResendVerificationRequest,
    db: Session = Depends(get_db),
):
    """Resend verification email to the specified address."""
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    if user.email_verified:
        return {"message": "Email is already verified"}

    # Delete any existing verification tokens
    db.query(EmailVerification).filter(
        EmailVerification.user_id == user.id
    ).delete()

    # Create new token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=Config.EMAIL_VERIFICATION_EXPIRE_HOURS)

    verification = EmailVerification(
        user_id=user.id,
        token=token,
        expires_at=expires_at,
    )
    db.add(verification)
    db.commit()

    # Send email
    if send_verification_email(user.email, token, user.name):
        return {"message": "Verification email sent"}
    else:
        raise HTTPException(
            status_code=503,
            detail={"error": "Failed to send verification email"},
        )


@settings_bp.post("/forgot-password")
def forgot_password(
    data: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    """Initiate password reset flow."""
    # Don't reveal whether the email exists for security
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user:
        return {"message": "If the email exists, a reset link has been sent"}

    # Delete any existing reset tokens
    db.query(PasswordReset).filter(
        PasswordReset.user_id == user.id
    ).delete()

    # Create new token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=Config.PASSWORD_RESET_EXPIRE_HOURS)

    reset_token = PasswordReset(
        user_id=user.id,
        token=token,
        expires_at=expires_at,
    )
    db.add(reset_token)
    db.commit()

    # Send email
    if send_password_reset_email(user.email, token, user.name):
        return {"message": "If the email exists, a reset link has been sent"}
    else:
        # Still return success to avoid information leakage
        return {"message": "If the email exists, a reset link has been sent"}


@settings_bp.post("/reset-password")
def reset_password(
    data: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    """Reset password with token."""
    reset_record = (
        db.query(PasswordReset)
        .filter(PasswordReset.token == data.token)
        .first()
    )

    if not reset_record:
        raise HTTPException(
            status_code=404,
            detail={"error": "Invalid or expired reset token"},
        )

    if reset_record.used:
        raise HTTPException(
            status_code=400,
            detail={"error": "Reset token already used"},
        )

    if reset_record.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail={"error": "Reset token has expired"},
        )

    user = db.query(User).filter(User.id == reset_record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    if len(data.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail={"error": "New password must be at least 8 characters"},
        )

    user.password_hash = get_password_hash(data.new_password)
    reset_record.used = True
    db.commit()

    return {"success": True, "message": "Password reset successful"}


@settings_bp.delete("/me")
def delete_account(
    data: DeleteAccountRequest,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Delete the current user's account."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={"error": "User not found"})

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=400,
            detail={"error": "Password is incorrect"},
        )

    # Delete user (cascade will remove related records)
    db.delete(user)
    db.commit()

    return {"success": True, "message": "Account deleted successfully"}