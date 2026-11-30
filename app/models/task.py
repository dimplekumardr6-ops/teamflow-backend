from datetime import datetime,timezone
from sqlalchemy import Integer,String,ForeignKey,Text, DateTime,UniqueConstraint
from app.database.connection import Base
from sqlalchemy.orm import Mapped,mapped_column,relationship


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    title: Mapped[str] = mapped_column(String(150), nullable=False)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(
        String(30),
        default="Created",
        nullable=False
    )

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False
    )

    assigned_to: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda:datetime.now(timezone.utc),
    )

    project = relationship("Project", back_populates="tasks")

    assignee = relationship(
        "User",
        foreign_keys=[assigned_to]
    )

    creator = relationship(
        "User",
        foreign_keys=[created_by]
    )
