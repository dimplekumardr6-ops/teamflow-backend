
# ============================================================
# IMPORTS
# ============================================================

from fastapi import APIRouter, Depends, HTTPException, status,Query
from sqlalchemy import select,asc,desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.models.team import Team
from app.schemas.team import (
    TeamCreate,
    TeamResponse,
    TeamUpdate,
    TeamPatch
)
from app.core.dependencies import get_current_user
from app.models import Team, TeamMembership, User


# ============================================================
# TEAM ROUTER CONFIGURATION
# ============================================================

team_router = APIRouter(
    prefix="/teams",
    tags=["Teams"]
)


# ============================================================
# 1. CREATE TEAM API
# POST /teams/
# ============================================================
@team_router.post(
    "/",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED
)
def create_team(
    team_data: TeamCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # Step 1: Create a new Team object
        new_team = Team(
            name=team_data.name,
            description=team_data.description
        )

        db.add(new_team)

        # Step 2: Generate the team ID
        db.flush()

        # Step 3: Create membership for the team creator
        # The creator automatically becomes the Manager
        membership = TeamMembership(
            user_id=current_user.id,
            team_id=new_team.id,
            member_role="Manager",
            designation="Team Lead"
        )

        db.add(membership)

        # Step 4: Save both records in one transaction
        db.commit()

        db.refresh(new_team)

        return new_team

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Team name already exists"
        )

# ============================================================
# 2. GET ALL TEAMS API
# Pagination + Filtering + Sorting
# GET /teams/
# ============================================================


@team_router.get(
    "/",
    response_model=list[TeamResponse],
    status_code=status.HTTP_200_OK
)
def get_teams(
    # Authentication dependency
    current_user: User = Depends(get_current_user),

    # Pagination parameters
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),

    # Filtering parameter
    search: str | None = Query(default=None, min_length=1),

    # Sorting parameters
    sort_by: str = Query(default="id"),
    order: str = Query(default="asc"),

    # Database dependency
    db: Session = Depends(get_db)
):

    # Step 1: Prepare the base query
    statement = select(Team)

    # Step 2: Apply filtering
    if search:
        statement = statement.where(
            Team.name.like(f"%{search}%")
        )

    # Step 3: Apply sorting
    allowed_sort_fields = {
        "id": Team.id,
        "name": Team.name
    }

    if sort_by not in allowed_sort_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sort field. Use id or name."
        )

    if order.lower() not in ["asc", "desc"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sort order. Use asc or desc."
        )

    sort_column = allowed_sort_fields[sort_by]

    if order.lower() == "desc":
        statement = statement.order_by(sort_column.desc())
    else:
        statement = statement.order_by(sort_column.asc())

    # Step 4: Apply pagination
    statement = statement.offset(skip).limit(limit)

    # Step 5: Execute the query
    result = db.execute(statement)

    # Step 6: Extract Team objects
    teams = result.scalars().all()

    return teams



# ============================================================
# 3. GET TEAM BY ID API
# GET /teams/{team_id}
# ============================================================

@team_router.get(
    "/{team_id}",
    response_model=TeamResponse,
    status_code=status.HTTP_200_OK
)
def get_team(
    team_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Step 1: Fetch the team
    statement = select(Team).where(
        Team.id == team_id
    )

    result = db.execute(statement)
    team = result.scalars().first()

    # Step 2: Check whether the team exists
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # Step 3: Find the requester's membership in this team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    # Step 4: Check whether the user belongs to this team
    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Step 5: Return the team
    return team


# ============================================================
# 4. UPDATE TEAM API (FULL UPDATE)
# PUT /teams/{team_id}
# ============================================================

@team_router.put(
    "/{team_id}",
    response_model=TeamResponse,
    status_code=status.HTTP_200_OK
)
def update_team(
    team_id: int,
    team_data: TeamUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Step 1: Fetch the existing team
    statement = select(Team).where(
        Team.id == team_id
    )

    result = db.execute(statement)
    team = result.scalars().first()

    # Step 2: Check whether the team exists
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # Step 3: Find the requester's membership in this team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    # Step 4: Check whether the requester belongs to this team
    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Step 5: Only Manager can update the team
    if requester_membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can update this team"
        )

    # Step 6: Update all editable fields
    try:
        team.name = team_data.name
        team.description = team_data.description

        db.commit()
        db.refresh(team)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Team name already exists"
        )

    # Step 7: Return updated team
    return team


# ============================================================
# 5. PATCH TEAM API (PARTIAL UPDATE)
# PATCH /teams/{team_id}
# ============================================================

@team_router.patch(
    "/{team_id}",
    response_model=TeamResponse,
    status_code=status.HTTP_200_OK
)
def patch_team(
    team_id: int,
    team_data: TeamPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Fetch the existing team
    statement = select(Team).where(Team.id == team_id)
    result = db.execute(statement)
    team = result.scalars().first()

    # Check whether the team exists
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # Check whether the current user is a member of this team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager can update the team
    if requester_membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can update this team"
        )

    # Extract only fields provided by the client
    update_data = team_data.model_dump(exclude_unset=True)

    # Reject empty PATCH requests
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided"
        )

    # Update only the provided fields
    for field, value in update_data.items():
        setattr(team, field, value)

    # Commit changes and handle duplicate names
    try:
        db.commit()
        db.refresh(team)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Team name already exists"
        )

    return team


# ============================================================
# 6. DELETE TEAM API
# DELETE /teams/{team_id}
# ============================================================


@team_router.delete(
    "/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_team(
    team_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Step 1: Fetch the existing team
    statement = select(Team).where(Team.id == team_id)
    result = db.execute(statement)
    team = result.scalars().first()

    # Step 2: Check whether the team exists
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # Step 3: Find the current user's membership
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    # Step 4: Check whether the user is a team member
    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Step 5: Only Manager can delete the team
    if requester_membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can delete this team"
        )

    # Step 6: Prevent deletion if the team has projects
    if team.projects:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete team because it has existing projects"
        )

    try:
        # Step 7: Delete memberships associated with this team
        db.query(TeamMembership).filter(
            TeamMembership.team_id == team_id
        ).delete(synchronize_session=False)

        # Step 8: Delete the team
        db.delete(team)

        # Step 9: Commit both deletions
        db.commit()

    except Exception:
        db.rollback()
        raise

    return None

 
