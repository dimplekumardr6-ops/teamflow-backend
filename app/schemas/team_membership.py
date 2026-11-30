from pydantic import BaseModel, ConfigDict,Field,EmailStr
from datetime import datetime


class TeamMembershipCreate(BaseModel):

    user_id: int = Field(gt=0)
    team_id: int = Field(gt=0)

    member_role: str = Field(
        default="Employee",
        min_length=3,
        max_length=20
    )

    designation: str | None = Field(
        default=None,
        max_length=100
    )

class InviterResponse(BaseModel):
    id: int
    name: str
    email:EmailStr

    model_config = ConfigDict(from_attributes=True)

class TeamMembershipResponse(BaseModel):
    id: int
    user_id: int
    team_id: int
    member_role: str
    designation: str | None
    joined_at: datetime
    invited_by: int | None
    inviter: InviterResponse | None

    model_config = ConfigDict(from_attributes=True)

class TeamMembershipUpdate(BaseModel):
    member_role: str = Field(
        min_length=3,
        max_length=20
    )

    designation: str | None = Field(
        default=None,
        max_length=100
    )

class TeamMembershipPatch(BaseModel):
    member_role: str | None = Field(
        default=None,
        min_length=3,
        max_length=20
    )

    designation: str | None = Field(
        default=None,
        max_length=100
    )

