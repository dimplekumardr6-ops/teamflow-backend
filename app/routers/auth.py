from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.dependencies.database import get_db
from app.schemas.auth import UserRegister,UserResponse,UserLogin
from app.models.user import User
from app.core.security import hash_password,verify_password, create_access_token


auth_router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)



@auth_router.post("/register", status_code=status.HTTP_201_CREATED,response_model=UserResponse)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    result = db.execute(
    select(User).where(User.email == user_data.email))

    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Email already registered")
    hashed_password = hash_password(user_data.password)

    new_user = User(
    name=user_data.name,
    email=user_data.email,
    hashed_password=hashed_password
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@auth_router.post("/login", status_code=status.HTTP_200_OK)
def login_user(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    result = db.execute(
        select(User).where(User.email == user_data.email)
    )

    user = result.scalar_one_or_none()  # Add parentheses

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    is_valid = verify_password(
        user_data.password,
        user.hashed_password
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
     # Generate JWT for authenticated user
    access_token = create_access_token(user.id)

    # Return access token
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }