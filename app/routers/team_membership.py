
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.user import User
from app.models.team import Team
from app.models.team_membership import TeamMembership
from app.schemas.team_membership import (
    TeamMembershipCreate,
    TeamMembershipResponse,
    TeamMembershipUpdate,
    TeamMembershipPatch
)
from app.dependencies.database import get_db
from app.core.dependencies import get_current_user


team_membership_router = APIRouter(
    prefix="/team-memberships",
    tags=["Team Memberships"]
)


# ==================================================
# POST - CREATE TEAM MEMBERSHIP
# ==================================================


@team_membership_router.post(
    "/",
    response_model=TeamMembershipResponse,
    status_code=status.HTTP_201_CREATED
)
def create_team_membership(
    membership_data: TeamMembershipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # 1. Check whether the user to be added exists
    user_statement = select(User).where(
        User.id == membership_data.user_id
    )
    user = db.execute(user_statement).scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # 2. Check whether the team exists
    team_statement = select(Team).where(
        Team.id == membership_data.team_id
    )
    team = db.execute(team_statement).scalars().first()

    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # 3. Check the requesting user's membership in this team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == membership_data.team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # 4. Check the requesting user's role
    requester_role = requester_membership.member_role

    if requester_role not in ["Manager", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to add team members"
        )

    # Validate the role being assigned
    if membership_data.member_role not in ["Employee", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role assignment"
        )

    # Only Manager can assign Admin
    if (
        requester_role == "Admin"
        and membership_data.member_role == "Admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin cannot assign Admin role"
        )

    # 5. Check whether the user is already a member
    existing_statement = select(TeamMembership).where(
        TeamMembership.user_id == membership_data.user_id,
        TeamMembership.team_id == membership_data.team_id
    )

    existing_membership = db.execute(
        existing_statement
    ).scalars().first()

    if existing_membership:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this team"
        )

    # 6. Create membership
    new_membership = TeamMembership(
        user_id=membership_data.user_id,
        team_id=membership_data.team_id,
        member_role=membership_data.member_role,
        designation=membership_data.designation,
        invited_by=current_user.id
    )

    # 7. Save membership
    try:
        db.add(new_membership)
        db.commit()
        db.refresh(new_membership)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Membership already exists or violates a database constraint"
        )

    # 8. return response
    return new_membership

# ==================================================
# GET - RETRIEVE ALL TEAM MEMBERSHIPS
# ==================================================

@team_membership_router.get(
    "/",
    response_model=list[TeamMembershipResponse],
    
)
def get_all_team_memberships(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    statement = select(TeamMembership)

    result = db.execute(statement)

    memberships = result.scalars().all()

    return memberships


# ==================================================
# GET - RETRIEVE TEAM MEMBERSHIP BY ID
# ==================================================


@team_membership_router.get(
    "/{membership_id}",
    response_model=TeamMembershipResponse
)
def get_team_membership(
    membership_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Find membership using its ID
    statement = select(TeamMembership).where(
        TeamMembership.id == membership_id
    )

    result = db.execute(statement)
    membership = result.scalars().first()

    # 2. Check whether membership exists
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team membership not found"
        )

    # 3. Return membership
    return membership

# ==================================================
# PUT - UPDATE TEAM MEMBERSHIP
# ==================================================


@team_membership_router.put(
    "/{membership_id}",
    response_model=TeamMembershipResponse
)
def update_team_membership(
    membership_id: int,
    membership_data: TeamMembershipUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Find the existing membership
    statement = select(TeamMembership).where(
        TeamMembership.id == membership_id
    )

    membership = db.execute(
        statement
    ).scalars().first()

    # 2. Check whether membership exists
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team membership not found"
        )

    # 3. Find the logged-in user's membership in the same team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == membership.team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    # 4. Check whether requester belongs to this team
    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # 5. Check requester's role
    requester_role = requester_membership.member_role

    if requester_role not in ["Manager", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update team membership"
        )

    # 6. Prevent updating your own membership
    if membership.user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update your own membership"
        )

    # 7. Validate the requested role
    if membership_data.member_role not in ["Employee", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role assignment"
        )

    # 8. Only Manager can change member roles
    # Admin cannot change an Employee's role
    if (
        requester_role == "Admin"
        and membership.member_role == "Employee"
        and membership_data.member_role != membership.member_role
        ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin cannot change member roles"
        )

    # 9. Admin cannot update another Admin's designation
    if (
        requester_role == "Admin"
        and membership.member_role == "Admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin cannot update another Admin"
        )

    # 10. Update membership fields
    membership.member_role = membership_data.member_role
    membership.designation = membership_data.designation

    # 11. Save changes
    try:
        db.commit()
        db.refresh(membership)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update team membership"
        )

    # 12. Return updated membership
    return membership


# ==================================================
# PATCH - PARTIALLY UPDATE TEAM MEMBERSHIP
# ==================================================


@team_membership_router.patch(
    "/{membership_id}",
    response_model=TeamMembershipResponse
)
def patch_team_membership(
    membership_id: int,
    membership_data: TeamMembershipPatch,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Find membership
    statement = select(TeamMembership).where(
        TeamMembership.id == membership_id
    )
    membership = db.execute(statement).scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team membership not found"
        )

    # 2. Find requester's membership in the same team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == membership.team_id
    )
    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # 3. Check requester's role
    requester_role = requester_membership.member_role

    if requester_role not in ["Manager", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update team membership"
        )

    # 4. Prevent self-update
    if membership.user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update your own membership"
        )

    # 5. Get supplied fields
    update_data = membership_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update"
        )

    # 6. Validate requested role
    if "member_role" in update_data:
        new_role = update_data["member_role"]

        if new_role not in ["Employee", "Admin"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role assignment"
            )

        if requester_role == "Admin" and new_role != membership.member_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin cannot change member roles"
            )

        if requester_role == "Admin" and membership.member_role == "Admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin cannot update another Admin"
            )

    # 7. Update supplied fields
    for field, value in update_data.items():
        setattr(membership, field, value)

    # 8. Save changes
    db.commit()
    db.refresh(membership)

    return membership


# ==================================================
# DELETE - REMOVE TEAM MEMBERSHIP
# ==================================================

@team_membership_router.delete(
    "/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_team_membership(
    membership_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Find membership to delete
    statement = select(TeamMembership).where(
        TeamMembership.id == membership_id
    )

    membership = db.execute(statement).scalars().first()

    # 2. Check whether membership exists
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team membership not found"
        )

    # 3. Find the requester's membership in the same team
    requester_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == membership.team_id
    )

    requester_membership = db.execute(
        requester_statement
    ).scalars().first()

    # 4. Check whether requester belongs to this team
    if not requester_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # 5. Only Manager can delete memberships
    if requester_membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can delete team memberships"
        )

    # 6. Prevent Manager from deleting their own membership
    if membership.user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Manager cannot delete their own membership"
        )


    # 7. Delete membership
    db.delete(membership)

    # 8. Save changes
    db.commit()

    return None