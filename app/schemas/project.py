from pydantic import BaseModel, Field, ConfigDict,field_validator,AliasPath
from enum import Enum

# ============================================================
# PROJECT CREATE SCHEMA
# ============================================================

class ProjectCreate(BaseModel):
    name: str
    description: str
    team_id: int = Field(gt=0)


# ============================================================
# PROJECT RESPONSE SCHEMA
# ============================================================

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AliasPath,
    field_validator
)

class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str | None
    team_id: int
    status: str

    created_by_name: str = Field(
        validation_alias=AliasPath("creator", "name")
    )

    active_status: str = Field(
        validation_alias="is_archived"
    )

    @field_validator("active_status", mode="before")
    @classmethod
    def convert_status(cls, value):
        return "Not Active" if value else "Active"

    model_config = ConfigDict(from_attributes=True)


#This defines the fixed list of allowed status values.
class ProjectStatus(str, Enum):
    CREATED = "Created"
    IN_PROGRESS = "In Progress"
    ON_HOLD = "On Hold"
    COMPLETED = "Completed"


#The request must contain a field called status.
#The value of status must belong to ProjectStatus.
class ProjectStatusUpdate(BaseModel):
    status: ProjectStatus

class ProjectUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)