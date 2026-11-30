from datetime import datetime, timezone
from sqlalchemy import(String,ForeignKey,DateTime,UniqueConstraint)
from sqlalchemy.orm import Mapped,mapped_column,relationship
from app.database.connection import Base

class TeamMembership(Base):
    # Table name in the database
    __tablename__ = "team_memberships"

    # Prevents the same user from joining the same team twice
    __table_args__ = (
        UniqueConstraint("user_id", "team_id", name="uq_user_team_membership"),
    )

    # Unique ID for each membership
    id: Mapped[int] = mapped_column(primary_key=True)

    # ID of the user who belongs to the team
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    # ID of the team
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)

    # User's role in the team (Manager, Admin or Employee)
    member_role: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Employee"
    )

    # User's job title (Python Developer, Team Lead, etc.)
    designation: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    # Date and time when the user joined the team
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # ID of the user who invited this member
    invited_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    # Connects membership to the User who belongs to the team
    user = relationship(
        "User",
        back_populates="memberships",
        foreign_keys=[user_id]
    )

    # Connects membership to its Team
    team = relationship(
        "Team",
        back_populates="memberships"
    )

    # Connects membership to the User who invited the member
    inviter = relationship(
        "User",
        foreign_keys=[invited_by]
    )