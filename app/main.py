from fastapi import FastAPI,Depends
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.models.user import User
from app.models.team import Team
from app.models.project import Project
from app.routers.users import user_router
from app.routers.teams import team_router
from app.routers.auth import auth_router
from app.routers.project import project_router
from app.routers.task import task_router

from app.routers.team_membership import team_membership_router
app=FastAPI(title="TeamFlow")

app.include_router(user_router)
app.include_router(team_router)
app.include_router(team_membership_router)
app.include_router(auth_router)
app.include_router(project_router)
app.include_router(task_router)

@app.get("/")
def home():
    return {"message":"Welcome to TeamFlow"}

@app.get("/health")
def health_check():
    return {
        "status":"healthy"
    }

@app.get("/users")
def get_users(db:Session=Depends(get_db)):
    return {"message":"Database session recived"}