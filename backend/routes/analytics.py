"""Analytics and dashboard endpoints."""

import logging
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from models import Detection, Feedback, User, APIKey, BulkJob, Team
from utils import get_current_user_id, get_current_user_id_optional

logger = logging.getLogger(__name__)

analytics_bp = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _get_user_team_id(user_id: int, db: Session) -> Optional[int]:
    """Get the team ID for a user if they belong to one."""
    user = db.query(User).filter(User.id == user_id).first()
    return user.team_id if user and user.team_id else None


@analytics_bp.get("/overview")
def overview(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=365),
):
    """Get an overview of detection activity for the current user."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    team_id = _get_user_team_id(user_id, db)

    base_query = db.query(Detection).filter(
        Detection.user_id == user_id,
        Detection.created_at >= cutoff,
    )

    total = base_query.count()
    real_count = base_query.filter(Detection.prediction == "real").count()
    fake_count = base_query.filter(Detection.prediction == "fake").count()

    avg_confidence = db.query(func.avg(Detection.confidence)).filter(
        Detection.user_id == user_id,
        Detection.created_at >= cutoff,
    ).scalar() or 0.0

    # Time series data (daily counts)
    daily_data = db.query(
        func.date(Detection.created_at).label("date"),
        func.count(Detection.id).label("count"),
        Detection.prediction,
    ).filter(
        Detection.user_id == user_id,
        Detection.created_at >= cutoff,
    ).group_by(
        func.date(Detection.created_at),
        Detection.prediction,
    ).all()

    time_series = {}
    for row in daily_data:
        date_str = row.date.isoformat() if hasattr(row.date, "isoformat") else str(row.date)
        if date_str not in time_series:
            time_series[date_str] = {"date": date_str, "real": 0, "fake": 0}
        time_series[date_str][row.prediction] = row.count

    return {
        "total_analyzed": total,
        "real_count": real_count,
        "fake_count": fake_count,
        "average_confidence": round(float(avg_confidence), 2),
        "time_series": sorted(time_series.values(), key=lambda x: x["date"]),
        "period_days": days,
    }


@analytics_bp.get("/detections")
def detections(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    prediction: Optional[str] = Query(None, pattern="^(real|fake)$"),
):
    """Get paginated list of detections with optional filtering."""
    cutoff = datetime.utcnow() - timedelta(days=days)

    query = db.query(Detection).filter(
        Detection.user_id == user_id,
        Detection.created_at >= cutoff,
    )

    if prediction:
        query = query.filter(Detection.prediction == prediction)

    total = query.count()
    items = (
        query.order_by(Detection.created_at.desc())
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


@analytics_bp.get("/stats/summary")
def stats_summary(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Quick summary stats for dashboard cards."""
    total_all_time = db.query(Detection).filter(Detection.user_id == user_id).count()
    total_this_month = db.query(Detection).filter(
        Detection.user_id == user_id,
        Detection.created_at >= datetime.utcnow() - timedelta(days=30),
    ).count()

    feedback_count = db.query(Feedback).filter(Feedback.user_id == user_id).count()
    api_keys_count = db.query(APIKey).filter(
        APIKey.user_id == user_id,
        APIKey.is_active == True,
    ).count()

    return {
        "total_detections_all_time": total_all_time,
        "total_detections_this_month": total_this_month,
        "feedback_submitted": feedback_count,
        "active_api_keys": api_keys_count,
    }


@analytics_bp.get("/confidence-distribution")
def confidence_distribution(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    bins: int = Query(10, ge=5, le=20),
):
    """Get confidence score distribution histogram."""
    results = db.query(Detection.confidence).filter(
        Detection.user_id == user_id,
    ).all()

    if not results:
        return {"bins": [], "labels": []}

    confidences = [float(r[0]) for r in results]
    min_conf, max_conf = min(confidences), max(confidences)
    if min_conf == max_conf:
        max_conf = min_conf + 1

    bin_edges = [
        min_conf + (max_conf - min_conf) * i / bins
        for i in range(bins + 1)
    ]

    hist = [0] * bins
    for c in confidences:
        idx = min(
            int((c - min_conf) / (max_conf - min_conf) * bins),
            bins - 1,
        )
        hist[idx] += 1

    return {
        "bins": hist,
        "labels": [f"{bin_edges[i]:.0f}-{bin_edges[i+1]:.0f}" for i in range(bins)],
    }


@analytics_bp.get("/team/stats")
def team_stats(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get team-level stats (only if user belongs to a team)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.team_id:
        return {"team": None, "message": "User is not part of a team"}

    team = db.query(Team).filter(Team.id == user.team_id).first()
    if not team:
        return {"team": None, "message": "Team not found"}

    # Team member stats
    members = db.query(User).filter(User.team_id == team.id).all()
    member_stats = []
    for m in members:
        detections_count = db.query(Detection).filter(
            Detection.user_id == m.id
        ).count()
        member_stats.append({
            "id": m.id,
            "name": m.name,
            "email": m.email,
            "detections": detections_count,
        })

    # Team-wide detections
    total_team_detections = db.query(Detection).filter(
        Detection.team_id == team.id
    ).count()

    return {
        "team": team.to_dict(),
        "members": member_stats,
        "total_detections": total_team_detections,
        "quota_used": team.used_quota,
        "quota_total": team.monthly_quota,
    }