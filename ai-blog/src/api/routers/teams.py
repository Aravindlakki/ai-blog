from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from src.db import get_db, Team, TeamMember, User
from src.api.routers.auth import get_current_user
from src.config import logger

router = APIRouter(prefix="/teams", tags=["Team Collaboration"])

# Pydantic Schemas
class TeamCreate(BaseModel):
    name: str

class MemberAdd(BaseModel):
    username_or_email: str
    role: str # admin, editor, viewer

# Endpoints
@router.post("")
def create_team(
    payload: TeamCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Check plan limitations
    if user.subscription_plan == "free":
        # Free users can only have 1 team (owner of 0 or 1)
        existing = db.query(Team).filter(Team.owner_id == user.id).count()
        if existing >= 1:
            raise HTTPException(
                status_code=400,
                detail="Free Tier users are limited to 1 team workspace. Upgrade to Pro/Enterprise to create more."
            )
            
    new_team = Team(
        name=payload.name,
        owner_id=user.id
    )
    db.add(new_team)
    db.commit()
    db.refresh(new_team)
    
    # Auto-add owner as Admin member
    owner_member = TeamMember(
        team_id=new_team.id,
        user_id=user.id,
        role="admin"
    )
    db.add(owner_member)
    db.commit()
    
    logger.info(f"Team '{payload.name}' (ID: {new_team.id}) created by owner {user.username}.")
    return {"message": "Team workspace created successfully.", "team_id": new_team.id}

@router.get("")
def list_teams(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Fetch teams owned or joined
    joined_ids = db.query(TeamMember.team_id).filter(TeamMember.user_id == user.id).all()
    joined_ids = [j[0] for j in joined_ids]
    
    teams = db.query(Team).filter(
        (Team.owner_id == user.id) | (Team.id.in_(joined_ids))
    ).all()
    
    return [
        {
            "id": t.id,
            "name": t.name,
            "owner_id": t.owner_id,
            "created_at": t.created_at,
            "is_owner": t.owner_id == user.id
        } for t in teams
    ]

@router.get("/{team_id}")
def get_team(
    team_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team workspace not found.")
        
    # Verify user is a member
    membership = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user.id
    ).first()
    if not membership and team.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Permission denied to access team details.")
        
    members = db.query(TeamMember).filter(TeamMember.team_id == team_id).all()
    members_list = []
    for m in members:
        member_user = db.query(User).filter(User.id == m.user_id).first()
        if member_user:
            members_list.append({
                "user_id": member_user.id,
                "username": member_user.username,
                "email": member_user.email,
                "role": m.role
            })
            
    return {
        "id": team.id,
        "name": team.name,
        "owner_id": team.owner_id,
        "members": members_list
    }

@router.post("/{team_id}/members")
def add_team_member(
    team_id: int,
    payload: MemberAdd,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team workspace not found.")
        
    # Verify editor has admin rights (owner or admin role)
    caller_member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user.id
    ).first()
    
    is_admin = (team.owner_id == user.id) or (caller_member and caller_member.role == "admin")
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only Team Admins or Workspace Owners can invite members.")

    # Find invited user
    target_user = db.query(User).filter(
        (User.username == payload.username_or_email) | (User.email == payload.username_or_email.lower())
    ).first()
    
    if not target_user:
        raise HTTPException(status_code=404, detail="User account not found.")

    # Check limits on membership
    if user.subscription_plan == "free":
        # Free users can only invite 1 member total
        existing_count = db.query(TeamMember).filter(TeamMember.team_id == team_id).count()
        if existing_count >= 2: # 1 owner + 1 guest
            raise HTTPException(
                status_code=400,
                detail="Free Tier teams are limited to 1 member. Upgrade to Pro/Enterprise to expand team seats."
            )
    elif user.subscription_plan == "pro":
        existing_count = db.query(TeamMember).filter(TeamMember.team_id == team_id).count()
        if existing_count >= 6: # 1 owner + 5 guests
            raise HTTPException(
                status_code=400,
                detail="Pro Tier teams are limited to 5 member seats. Upgrade to Enterprise for unlimited seats."
            )

    # Check if already a member
    exists = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == target_user.id
    ).first()
    
    if exists:
        raise HTTPException(status_code=400, detail="User is already a member of this team.")

    new_member = TeamMember(
        team_id=team_id,
        user_id=target_user.id,
        role=payload.role
    )
    db.add(new_member)
    db.commit()
    
    logger.info(f"User {target_user.username} added to team ID {team_id} with role '{payload.role}' by {user.username}.")
    return {"message": f"Successfully added {target_user.username} to team."}

@router.delete("/{team_id}/members/{target_user_id}")
def remove_team_member(
    team_id: int,
    target_user_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team workspace not found.")
        
    # Check permissions
    caller_member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user.id
    ).first()
    
    is_admin = (team.owner_id == user.id) or (caller_member and caller_member.role == "admin")
    if not is_admin and user.id != target_user_id: # A user can remove themselves
        raise HTTPException(status_code=403, detail="Permission denied to remove team member.")

    member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == target_user_id
    ).first()
    
    if not member:
        raise HTTPException(status_code=404, detail="User is not a member of this team.")
        
    db.delete(member)
    db.commit()
    
    logger.info(f"User ID {target_user_id} removed from team ID {team_id} by {user.username}.")
    return {"message": "Member removed successfully."}
