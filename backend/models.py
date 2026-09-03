from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text, JSON
)
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    detections = relationship("Detection", back_populates="user", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    team = relationship("Team", back_populates="members", foreign_keys=[team_id])

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "email_verified": self.email_verified,
            "is_admin": self.is_admin,
            "team_id": self.team_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }


class Detection(Base):
    __tablename__ = "detections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)

    file_name = Column(String(255), nullable=False)
    upload_path = Column(String(512), nullable=False)
    file_hash = Column(String(64), nullable=True, index=True)
    duration_seconds = Column(Float, nullable=True)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)

    prediction = Column(String(30), nullable=False)
    confidence = Column(Float, nullable=False)
    prob_real = Column(Float, nullable=False)
    prob_fake = Column(Float, nullable=False)

    has_spectrogram = Column(Boolean, default=False, nullable=False)
    spectrogram_path = Column(String(512), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="detections")
    team = relationship("Team", back_populates="detections")
    feedback_list = relationship("Feedback", back_populates="detection", cascade="all, delete-orphan")
    disputes = relationship("Dispute", back_populates="detection", cascade="all, delete-orphan")
    shares = relationship("Share", back_populates="detection", cascade="all, delete-orphan")

    def to_dict(self, include_relations=False):
        data = {
            "id": self.id,
            "file_name": self.file_name,
            "upload_path": self.upload_path,
            "duration_seconds": self.duration_seconds,
            "prediction": self.prediction,
            "confidence": self.confidence,
            "probabilities": {
                "real": self.prob_real,
                "fake": self.prob_fake,
            },
            "has_spectrogram": self.has_spectrogram,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_relations:
            data["feedback_count"] = len(self.feedback_list)
            data["dispute_count"] = len(self.disputes)
        return data


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(Integer, ForeignKey("detections.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    is_correct = Column(Boolean, nullable=False)
    correct_label = Column(String(30), nullable=True)
    comment = Column(Text, nullable=True)
    agreement_type = Column(String(30), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="feedback")
    detection = relationship("Detection", back_populates="feedback_list")

    def to_dict(self):
        return {
            "id": self.id,
            "detection_id": self.detection_id,
            "user_id": self.user_id,
            "is_correct": self.is_correct,
            "correct_label": self.correct_label,
            "comment": self.comment,
            "agreement_type": self.agreement_type,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class APIKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)

    name = Column(String(100), nullable=False)
    key_id = Column(String(32), unique=True, nullable=False, index=True)
    key_hash = Column(String(255), nullable=False)
    key_prefix = Column(String(12), nullable=False)

    permissions = Column(JSON, default=list, nullable=False)
    rate_limit = Column(Integer, default=100, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="api_keys")

    def to_dict(self, include_key=False):
        data = {
            "id": self.id,
            "name": self.name,
            "key_id": self.key_id,
            "key_prefix": self.key_prefix,
            "permissions": self.permissions,
            "rate_limit": self.rate_limit,
            "is_active": self.is_active,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_key:
            data["key"] = self._plaintext_key
        return data


class Dispute(Base):
    __tablename__ = "disputes"

    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(Integer, ForeignKey("detections.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    reason = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    suggested_label = Column(String(30), nullable=True)
    evidence_url = Column(String(512), nullable=True)

    status = Column(String(30), default="pending", nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    detection = relationship("Detection", back_populates="disputes")
    user = relationship("User", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewer_id])

    def to_dict(self):
        return {
            "id": self.id,
            "detection_id": self.detection_id,
            "user_id": self.user_id,
            "reason": self.reason,
            "description": self.description,
            "suggested_label": self.suggested_label,
            "evidence_url": self.evidence_url,
            "status": self.status,
            "reviewer_id": self.reviewer_id,
            "review_notes": self.review_notes,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Share(Base):
    __tablename__ = "shares"

    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(Integer, ForeignKey("detections.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    share_id = Column(String(32), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=True)
    is_public = Column(Boolean, default=True, nullable=False)
    include_audio = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    view_count = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    detection = relationship("Detection", back_populates="shares")

    def to_dict(self):
        return {
            "id": self.id,
            "detection_id": self.detection_id,
            "share_id": self.share_id,
            "title": self.title,
            "is_public": self.is_public,
            "include_audio": self.include_audio,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "view_count": self.view_count,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Webhook(Base):
    __tablename__ = "webhooks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)

    name = Column(String(100), nullable=False)
    url = Column(String(512), nullable=False)
    secret = Column(String(64), nullable=False)
    events = Column(JSON, default=list, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_triggered_at = Column(DateTime, nullable=True)
    failure_count = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "events": self.events,
            "is_active": self.is_active,
            "last_triggered_at": self.last_triggered_at.isoformat() if self.last_triggered_at else None,
            "failure_count": self.failure_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan = Column(String(30), default="free", nullable=False)
    max_members = Column(Integer, default=5, nullable=False)
    monthly_quota = Column(Integer, default=100, nullable=False)
    used_quota = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    members = relationship(
        "User", back_populates="team", foreign_keys="User.team_id"
    )
    detections = relationship("Detection", back_populates="team")
    invitations = relationship("TeamInvitation", back_populates="team", cascade="all, delete-orphan")

    def to_dict(self, include_members=False):
        data = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "owner_id": self.owner_id,
            "plan": self.plan,
            "max_members": self.max_members,
            "monthly_quota": self.monthly_quota,
            "used_quota": self.used_quota,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_members:
            data["member_count"] = len(self.members)
        return data


class TeamInvitation(Base):
    __tablename__ = "team_invitations"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    inviter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    email = Column(String(180), nullable=False)
    token = Column(String(64), unique=True, nullable=False, index=True)
    role = Column(String(30), default="member", nullable=False)
    status = Column(String(30), default="pending", nullable=False)
    expires_at = Column(DateTime, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    team = relationship("Team", back_populates="invitations")

    def to_dict(self):
        return {
            "id": self.id,
            "team_id": self.team_id,
            "email": self.email,
            "role": self.role,
            "status": self.status,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EmailVerification(Base):
    __tablename__ = "email_verifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "used": self.used,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "used": self.used,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class BulkJob(Base):
    __tablename__ = "bulk_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)

    job_id = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=True)
    total_files = Column(Integer, nullable=False)
    completed = Column(Integer, default=0, nullable=False)
    failed = Column(Integer, default=0, nullable=False)
    status = Column(String(30), default="pending", nullable=False, index=True)
    results = Column(JSON, default=list, nullable=False)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "job_id": self.job_id,
            "name": self.name,
            "total_files": self.total_files,
            "completed": self.completed,
            "failed": self.failed,
            "status": self.status,
            "results": self.results,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
