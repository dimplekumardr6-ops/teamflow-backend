from sqlalchemy import String,ForeignKey,Boolean,UniqueConstraint
from app.database.connection import Base
from sqlalchemy.orm import Mapped,mapped_column,relationship


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        UniqueConstraint(
            "team_id",
            "name",
            name="uq_project_name_per_team"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="Created",
        nullable=False
    )

    is_archived: Mapped[bool] = mapped_column(
        "Active_status",
        Boolean,
        default=False,
        nullable=False
    )

    team = relationship("Team", back_populates="projects")
    creator = relationship("User",back_populates="created_projects")

    tasks = relationship(
        "Task",
        back_populates="project"
    )