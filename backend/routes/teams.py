"""Team management endpoints for collaborative usage."""

import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from models import Team, User, TeamInvitation
from utils import get_current_user_id

logger = logging.getLogger(__name__)

teams_bp = APIRouter(prefix="/api/teams", tags=["teams"])


class TeamCreate(BaseModel):
    name: str
    plan: str = "free"


class InviteMember(BaseModel):
    email: str
    role: str = "member"


class UpdateTeam(BaseModel):
    name: Optional[str] = None
    plan: Optional[str] = None
    max_members: Optional[int] = None


@teams_bp.post("/")
def create_team(
    data: TeamCreate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new team."""
    if data.plan not in ("free", "pro", "enterprise"):
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid plan. Must be free, pro, or enterprise"},
        )

    slug = data.name.lower().replace(" ", "-")[:50]
    if not slug:
        slug = secrets.token_hex(8)

    # Check if slug already exists
    existing = db.query(Team).filter(Team.slug == slug).first()
    if existing:
        slug = f"{slug}-{secrets.token_hex(4)}"

    team = Team(
        name=data.name,
        slug=slug,
        owner_id=user_id,
        plan=data.plan,
    )
    db.add(team)
    db.commit()
    db.refresh(team)

    # Owner becomes a member automatically
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.team_id = team.id
        db.commit()

    return team.to_dict()


@teams_bp.get("/{team_id}")
def get_team(
    team_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    include_members: bool = False,
):
    """Get team details."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail={"error": "Team not found"})

    # Check if user is a member or the owner
    if team.owner_id != user_id and not any(m.id == user_id for m in team.members):
        raise HTTPException(status_code=403, detail={"error": "Access denied"})

    return team.to_dict(include_members=include_members)


@teams_bp.put("/{team_id}")
def update_team(
    team_id: int,
    data: UpdateTeam,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update team settings (owner only)."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail={"error": "Team not found"})

    if team.owner_id != user_id:
        raise HTTPException(status_code=403, detail={"error": "Only the team owner can update settings"})

    if data.name:
        team.name = data.name
    if data.plan:
        team.plan = data.plan
    if data.max_members is not None:
        team.max_members = data.max_members

    db.commit()
    db.refresh(team)
    return team.to_dict()


@teams_bp.delete("/{team_id}")
def delete_team(
    team_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Delete a team (owner only)."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail={"error": "Team not found"})

    if team.owner_id != user_id:
        raise HTTPException(status_code=403, detail={"error": "Only the team owner can delete the team"})

    db.delete(team)
    db.commit()
    return {"success": True, "message": "Team deleted"}


@teams_bp.get("/{team_id}/members")
def list_members(
    team_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List team members."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail={"error": "Team not found"})

    if team.owner_id != user_id and not any(m.id == user_id for m in team.members):
        raise HTTPException(status_code=403, detail={"error": "Access denied"})

    return {
        "members": [m.to_dict() for m in team.members],
        "total": len(team.members),
        "max_members": team.max_members,
    }


@teams_bp.post("/{team_id}/invite")
def invite_member(
    team_id: int,
    data: InviteMember,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Invite a member to the team."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail={"error": "Team not found"})

    if team.owner_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={"error": "Only team owners can invite members"},
        )

    # Check if member already exists
    existing_user = db.query(User).filter(User.email == data.email).first()
    if existing_user:
        if existing_user.team_id:
            raise HTTPException(
                status_code=409,
                detail={"error": "User already belongs to a team"},
            )
        existing_user.team_id = team_id
        db.commit()
        return {"message": "User added to team", "user": existing_user.to_dict()}

    # Create invitation
    token = secrets.token_hex(16)
    invitation = TeamInvitation(
        team_id=team_id,
        inviter_id=user_id,
        email=data.email,
        token=token,
        role=data.role,
        expires_at=datetime.utcnow() + timedelta(days=Config.TEAM_INVITE_EXPIRE_DAYS),
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)

    return {
        "invitation": invitation.to_dict(),
        "invite_url": f"/team/invite/{token}",
    }