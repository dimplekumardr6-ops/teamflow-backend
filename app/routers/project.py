
# ============================================================
# IMPORTS
# ============================================================

# FastAPI dependencies and response handling
from fastapi import APIRouter, Depends, HTTPException, status, Query

# SQLAlchemy database operations
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

# Application models
from app.models import User, Project, TeamMembership, Team

# Pydantic schemas
from app.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
    ProjectStatusUpdate
)

# Database and authentication dependencies
from app.dependencies.database import get_db
from app.core.dependencies import get_current_user


# ============================================================
# PROJECT ROUTER CONFIGURATION
# ============================================================

project_router = APIRouter(
    prefix="/projects",
    tags=["projects"]
)


# ============================================================
# 1. CREATE PROJECT
# Only Team Manager can create projects.
# Maximum 5 active projects are allowed per team.
# ============================================================

@project_router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED
)
def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Lock the team row to protect the active project limit
    team_statement = (
        select(Team)
        .where(Team.id == project_data.team_id)
        .with_for_update()
    )

    team = db.execute(team_statement).scalars().first()

    # Verify that the requested team exists
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )

    # Verify that the current user belongs to this team
    membership_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == project_data.team_id
    )

    membership = db.execute(
        membership_statement
    ).scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager can create projects
    if membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can create projects"
        )

    # Count active projects belonging to this team
    project_count_statement = select(
        func.count(Project.id)
    ).where(
        Project.team_id == project_data.team_id,
        Project.is_archived.is_(False)
    )

    project_count = db.execute(
        project_count_statement
    ).scalar_one()

    # Enforce the maximum active project limit
    if project_count >= 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team has reached the maximum active project limit"
        )

    # Create a new Project object
    project = Project(
        name=project_data.name,
        description=project_data.description,
        team_id=project_data.team_id,
        created_by=current_user.id
    )

    try:
        # Add and save the project
        db.add(project)
        db.commit()
        db.refresh(project)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create project due to a database constraint"
        )

    except Exception:
        db.rollback()
        raise

    return project


# ============================================================
# 2. GET ALL PROJECTS
# Users can view projects belonging to their teams.
# Supports pagination and optional filters.
# ============================================================

@project_router.get(
    "/",
    response_model=list[ProjectResponse]
)
def get_all_projects(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    team_id: int | None = None,
    project_name: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Retrieve team IDs where the current user is a member
    membership_statement = select(TeamMembership.team_id).where(
        TeamMembership.user_id == current_user.id
    )

    # Retrieve projects only from the user's teams
    project_statement = select(Project).where(
        Project.team_id.in_(membership_statement)
    )

    # Apply optional team filter
    if team_id is not None:
        project_statement = project_statement.where(
            Project.team_id == team_id
        )

    # Apply optional project-name filter
    if project_name:
        project_statement = project_statement.where(
            Project.name.ilike(f"%{project_name}%")
        )

    # Apply sorting and pagination
    project_statement = project_statement.order_by(
        Project.id.asc()
    ).limit(limit).offset((page - 1) * limit)

    # Execute query and retrieve all matching projects
    projects = db.execute(
        project_statement
    ).scalars().all()

    return projects


# ============================================================
# 3. GET PROJECT BY ID
# Only members of the project's team can view it.
# ============================================================

@project_router.get(
    "/{project_id}",
    response_model=ProjectResponse
)
def get_project_by_id(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Join Project and TeamMembership to verify team membership
    project_statement = (
        select(Project)
        .join(
            TeamMembership,
            TeamMembership.team_id == Project.team_id
        )
        .where(
            Project.id == project_id,
            TeamMembership.user_id == current_user.id
        )
    )

    project = db.execute(
        project_statement
    ).scalars().first()

    # Handle missing project or unauthorized team membership
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    return project


# ============================================================
# 4. UPDATE PROJECT
# Only Team Manager can update project details.
# Archived projects cannot be modified.
# ============================================================

@project_router.put(
    "/{project_id}",
    response_model=ProjectResponse
)
def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Retrieve project using its primary key
    project = db.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Verify current user's membership in the project's team
    membership_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == project.team_id
    )

    membership = db.execute(
        membership_statement
    ).scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager can update project details
    if membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can update projects"
        )

    # Prevent modification of archived projects
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Archived projects cannot be modified"
        )

    # Update project fields
    project.name = project_data.name
    project.description = project_data.description

    try:
        db.commit()
        db.refresh(project)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A project with this name already exists in this team"
        )

    return project


# ============================================================
# 5. UPDATE PROJECT STATUS
# Only Team Manager can update project progress.
# ============================================================

@project_router.patch(
    "/{project_id}/status",
    response_model=ProjectResponse
)
def update_project_status(
    project_id: int,
    project_data: ProjectStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Retrieve project using its primary key
    project = db.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Verify team membership
    membership_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == project.team_id
    )

    membership = db.execute(
        membership_statement
    ).scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager can update project status
    if membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can update project status"
        )

    # Archived projects cannot be modified
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Archived projects cannot be modified"
        )

    # Extract string value from ProjectStatus Enum
    project.status = project_data.status.value

    # Save changes to database
    db.commit()
    db.refresh(project)

    return project


# ============================================================
# 6. ARCHIVE PROJECT
# Only Team Manager can archive a project.
# Soft archive instead of permanent deletion.
# ============================================================

@project_router.patch(
    "/{project_id}/archive",
    response_model=ProjectResponse
)
def archive_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Retrieve project using its primary key
    project = db.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Verify team membership
    membership_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == project.team_id
    )

    membership = db.execute(
        membership_statement
    ).scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager can archive projects
    if membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can archive projects"
        )

    # Prevent archiving an already archived project
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Project is already archived"
        )

    # Soft archive the project
    project.is_archived = True

    # Save changes to database
    db.commit()
    db.refresh(project)

    return project


# ============================================================
# 7. RESTORE PROJECT
# Only Team Manager can restore an archived project.
# Maximum 5 active projects are allowed per team.
# ============================================================

@project_router.patch(
    "/{project_id}/restore",
    response_model=ProjectResponse
)
def restore_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Retrieve project using its primary key
    project = db.get(Project, project_id)

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Lock the team row to protect the active project limit
    team_statement = (
        select(Team)
        .where(Team.id == project.team_id)
        .with_for_update()
    )

    team = db.execute(team_statement).scalars().first()

    # Verify team membership
    membership_statement = select(TeamMembership).where(
        TeamMembership.user_id == current_user.id,
        TeamMembership.team_id == project.team_id
    )

    membership = db.execute(
        membership_statement
    ).scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager can restore projects
    if membership.member_role != "Manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager can restore projects"
        )

    # A project must be archived before it can be restored
    if not project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Project is already active"
        )

    # Count existing active projects in the same team
    project_count_statement = select(
        func.count(Project.id)
    ).where(
        Project.team_id == project.team_id,
        Project.is_archived.is_(False)
    )

    project_count = db.execute(
        project_count_statement
    ).scalar_one()

    # Enforce maximum active project limit
    if project_count >= 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team has reached the maximum active project limit"
        )

    # Restore project by changing archive status
    project.is_archived = False

    # Save changes to database
    db.commit()
    db.refresh(project)

    return project
