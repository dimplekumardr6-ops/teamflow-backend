# =====================================================
# TASK ROUTER
# =====================================================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models import User
from app.dependencies.database import get_db
from app.models import Task
from app.models import Project
from app.models import TeamMembership
from app.schemas.task import TaskCreate, TaskResponse,TaskUpdate,TaskStatusUpdate

from fastapi import Query
from app.schemas.task import TaskStatus
from sqlalchemy.exc import IntegrityError

# Import get_current_user from your existing authentication dependency
from app.core.dependencies import get_current_user


task_router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)

# ============================================================
# 1. CREATE TASK
# Only Team Manager and Admin can create tasks.
# Assigned user must belong to the same team.
# ============================================================

@task_router.post(
    "/",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED
)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check whether the project exists
    project = db.get(Project, task_data.project_id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Check whether the project is archived
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tasks in archived projects cannot be modified"
        )

    # Check current user's membership in the project team
    membership = db.scalar(
        select(TeamMembership).where(
            TeamMembership.user_id == current_user.id,
            TeamMembership.team_id == project.team_id
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Only Manager and Admin can create tasks
    if membership.member_role not in ["Manager", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager or Admin can create tasks"
        )

    # Verify that the assigned user belongs to the same team
    if task_data.assigned_to is not None:

        assigned_membership = db.scalar(
            select(TeamMembership).where(
                TeamMembership.user_id == task_data.assigned_to,
                TeamMembership.team_id == project.team_id
            )
        )

        if assigned_membership is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assigned user is not a member of this team"
            )

    try:
        # Create the Task object
        new_task = Task(
            title=task_data.title,
            description=task_data.description,
            project_id=task_data.project_id,
            assigned_to=task_data.assigned_to,
            created_by=current_user.id
        )

        # Add task to the database session
        db.add(new_task)

        # Commit the transaction
        db.commit()

        # Refresh to retrieve database-generated values
        db.refresh(new_task)

        return new_task

    except IntegrityError:
        # Roll back the failed database transaction
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create task due to a database constraint"
        )

    except Exception:
        # Roll back if any unexpected error occurs
        db.rollback()
        raise


# ============================================================
# 2. GET ALL TASKS
# Any team member can view tasks belonging to their team.
# Supports pagination and filtering by project and status.
# ============================================================

@task_router.get(
    "/",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK
)
def get_all_tasks(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    project_id: int | None = None,
    task_status: TaskStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Get all team IDs where the current user is a member
    membership_statement = select(
        TeamMembership.team_id
    ).where(
        TeamMembership.user_id == current_user.id
    )

    # Get tasks belonging to projects in those teams
    statement = (
        select(Task)
        .join(Project, Task.project_id == Project.id)
        .where(Project.team_id.in_(membership_statement))
    )

    # Filter tasks by project ID if provided
    if project_id is not None:
        statement = statement.where(
            Task.project_id == project_id
        )

    # Filter tasks by status if provided
    if task_status is not None:
        statement = statement.where(
            Task.status == task_status.value
        )

    # Sort tasks by ID in ascending order
    statement = statement.order_by(Task.id.asc())

    # Apply pagination
    statement = statement.limit(limit).offset(
        (page - 1) * limit
    )

    # Execute query and retrieve all tasks
    tasks = db.scalars(statement).all()

    return tasks


# ============================================================
# 3. GET TASK BY ID
# Any member of the project team can view the task.
# Non-members cannot access the task.
# ============================================================

@task_router.get(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK
)
def get_task_by_id(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Find the task using its ID
    task = db.get(Task, task_id)

    # Check whether the task exists
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Find the project associated with this task
    project = db.get(Project, task.project_id)

    # Check whether the project exists
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Check whether the current user belongs to the project team
    membership = db.scalar(
        select(TeamMembership).where(
            TeamMembership.user_id == current_user.id,
            TeamMembership.team_id == project.team_id
        )
    )

    # Reject users who are not team members
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Return the requested task
    return task


# ============================================================
# 4. UPDATE TASK
# Manager/Admin can update task details.
# Employee can update status only for tasks assigned to them.
# ============================================================

@task_router.put(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK
)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Find the task using its ID
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Find the project associated with the task
    project = db.get(Project, task.project_id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    #. Prevent changes in archived projects
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tasks in archived projects cannot be modified"
        )
    
    # Check current user's membership in the project team
    membership = db.scalar(
        select(TeamMembership).where(
            TeamMembership.user_id == current_user.id,
            TeamMembership.team_id == project.team_id
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # Manager and Admin can update all task details
    if membership.member_role in ["Manager", "Admin"]:

        # Update task title
        task.title = task_data.title

        # Update task description
        task.description = task_data.description

        # Update task status
        task.status = task_data.status.value

        # Verify the new assigned user belongs to the same team
        if task_data.assigned_to is not None:

            assigned_membership = db.scalar(
                select(TeamMembership).where(
                    TeamMembership.user_id == task_data.assigned_to,
                    TeamMembership.team_id == project.team_id
                )
            )

            if assigned_membership is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assigned user is not a member of this team"
                )

        task.assigned_to = task_data.assigned_to

    # Employee can update status only for their assigned task
    elif membership.member_role == "Employee":

        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update tasks assigned to you"
            )

        task.status = task_data.status.value

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this task"
        )

    try:
        # Save the updated task
        db.commit()

        # Refresh the task with updated database values
        db.refresh(task)

        return task

    except IntegrityError:
        # Roll back failed database transaction
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to update task due to a database constraint"
        )

    except Exception:
        # Roll back unexpected database errors
        db.rollback()
        raise

# ============================================================
# 5. UPDATE TASK STATUS
# Manager and Admin can update any task status.
# Employee can update only their assigned task status.
# ============================================================

@task_router.patch("/{task_id}/status", response_model=TaskResponse)
def update_task_status(
    task_id: int,
    task_data: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # 1. Find the task
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # 2. Find the project associated with the task
    project = db.get(Project, task.project_id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # 3. Prevent changes in archived projects
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tasks in archived projects cannot be modified"
        )

    # 4. Check team membership
    membership = db.scalar(
        select(TeamMembership).where(
            TeamMembership.user_id == current_user.id,
            TeamMembership.team_id == project.team_id
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # 5. Check role-based permissions
    if membership.member_role in ["Manager", "Admin"]:
        pass

    elif membership.member_role == "Employee":

        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update tasks assigned to you"
            )

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this task"
        )

    # 6. Update only the task status
    task.status = task_data.status.value

    # 7. Save changes
    try:
        db.commit()
        db.refresh(task)
        return task

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to update task status"
        )

    except Exception:
        db.rollback()
        raise

# ============================================================
# 6. DELETE TASK
# Only Team Manager and Admin can delete tasks.
# Employees cannot delete tasks.
# ============================================================

@task_router.delete("/{task_id}", status_code=status.HTTP_200_OK)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # 1. Find the task using its ID
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # 2. Find the project associated with the task
    project = db.get(Project, task.project_id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # 3. Check whether the project is archived
    if project.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tasks in archived projects cannot be deleted"
        )

    # 4. Check team membership
    membership = db.scalar(
        select(TeamMembership).where(
            TeamMembership.user_id == current_user.id,
            TeamMembership.team_id == project.team_id
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    # 5. Check role-based permissions
    if membership.member_role not in ["Manager", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Manager and Admin can delete tasks"
        )

    # 6. Delete the task
    try:
        db.delete(task)
        db.commit()

        return {
            "message": "Task deleted successfully"
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to delete task due to a database constraint"
        )

    except Exception:
        db.rollback()
        raise