
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field,AliasPath


class TaskStatus(str, Enum):
    CREATED = "Created"
    ASSIGNED = "Assigned"
    COMPLETED = "Completed"


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str | None = None
    project_id: int
    assigned_to: int | None = None


class TaskUpdate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str | None = None
    status: TaskStatus = TaskStatus.CREATED
    assigned_to: int | None = None

class TaskStatusUpdate(BaseModel):
    status: TaskStatus

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    status: TaskStatus
    project_id: int
    assigned_to: int | None
    created_by: int
    created_by_name: str = Field(
        validation_alias=AliasPath("creator", "name")
    )
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
