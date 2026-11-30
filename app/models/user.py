from sqlalchemy import String,Integer
from sqlalchemy.orm import Mapped,mapped_column,relationship
from app.database.connection import Base

#4.Create User Model
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100),nullable=False)
    email:Mapped[str]=mapped_column(String(150),nullable=False,unique=True)
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    #TeamMembership model has two foreign keys pointing to User
    memberships = relationship(
        "TeamMembership",
        back_populates="user",#Connects to the reverse relationship named user
        foreign_keys="TeamMembership.user_id"#We explicitly tell SQLAlchemy to use user_id for the membership relationship.
    )


    created_projects = relationship(
        "Project",
        back_populates="creator"
    )