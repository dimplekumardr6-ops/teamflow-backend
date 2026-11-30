
from pydantic import BaseModel, ConfigDict, Field


# Schema for validating data when creating a team.
class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=255)


# Schema for defining the structure of team data returned by the API.
class TeamResponse(BaseModel):
    id: int
    name: str
    description: str | None

    # Allows Pydantic to read data from SQLAlchemy model attributes.
    model_config = ConfigDict(from_attributes=True)


# Schema for validating data when updating a team completely.
class TeamUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=255)


# Schema for validating data when partially updating a team.
class TeamPatch(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )
    description: str | None = Field(
        default=None,
        max_length=255
    )
