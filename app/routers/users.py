
# ============================================================
# IMPORTS
# ============================================================

from fastapi import APIRouter, Depends, status, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import func, asc, desc, select

from app.dependencies.database import get_db
from app.models.user import User

from app.schemas.user import (
    UserResponse,
    UserUpdate,
    UserPatch,
    PasswordChange
)

from app.core.security import verify_password, hash_password
from app.core.dependencies import get_current_user


# ============================================================
# USER ROUTER CONFIGURATION
# ============================================================

user_router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


# ============================================================
# 1. GET ALL USERS API
# GET /users/
# AUTHENTICATION REQUIRED
# ============================================================

@user_router.get(
    "/",
    response_model=list[UserResponse]
)
def get_all_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    statement = select(User).where(
        User.id == current_user.id
    )

    result = db.execute(statement)
    users = result.scalars().all()

    return users


# ============================================================
# 2. PAGINATION, FILTERING AND SORTING API
# GET /users/pagination
# AUTHENTICATION REQUIRED
# ============================================================

@user_router.get(
    "/pagination",
    response_model=list[UserResponse]
)
def get_paginated_records(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    name: str | None = None,
    email: str | None = None,
    sort_order: str = Query(
        default="asc",
        pattern="^(asc|desc)$"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    offset = (page - 1) * limit

    query = db.query(User).filter(
        User.id == current_user.id
    )

    # Apply name filter
    if name:
        query = query.filter(
            func.lower(User.name).like(
                f"%{name.lower()}%"
            )
        )

    # Apply email filter
    if email:
        query = query.filter(
            func.lower(User.email).like(
                f"%{email.lower()}%"
            )
        )

    # Apply sorting
    if sort_order == "desc":
        query = query.order_by(desc(User.id))
    else:
        query = query.order_by(asc(User.id))

    users = query.offset(offset).limit(limit).all()

    return users


# ============================================================
# 3. SEARCH USERS API
# GET /users/search
# AUTHENTICATION REQUIRED
# ============================================================

@user_router.get(
    "/search",
    response_model=list[UserResponse]
)
def search_users(
    name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    statement = select(User).where(
        User.id == current_user.id,
        func.lower(User.name).like(
            f"%{name.lower()}%"
        )
    )

    result = db.execute(statement)
    users = result.scalars().all()

    return users


# ============================================================
# 4. CHANGE PASSWORD API
# PATCH /users/me/password
# AUTHENTICATION REQUIRED
# ============================================================

@user_router.patch(
    "/me/password",
    status_code=status.HTTP_200_OK
)
def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Verify current password
    if not verify_password(
        password_data.current_password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    # Prevent using the same password again
    if verify_password(
        password_data.new_password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different"
        )

    # Hash and save the new password
    current_user.hashed_password = hash_password(
        password_data.new_password
    )

    db.commit()

    return {
        "message": "Password updated successfully"
    }


# ============================================================
# 5. GET USER BY ID API
# GET /users/{user_id}
# AUTHENTICATION + AUTHORIZATION REQUIRED
# ============================================================

@user_router.get(
    "/{user_id}",
    response_model=UserResponse
)
def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check ownership
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this user"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user


# ============================================================
# 6. UPDATE USER API - FULL UPDATE
# PUT /users/{user_id}
# AUTHENTICATION + AUTHORIZATION REQUIRED
# ============================================================

@user_router.put(
    "/{user_id}",
    response_model=UserResponse
)
def update_user_by_id(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check ownership
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this user"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    user.name = user_data.name
    user.email = user_data.email

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
        )

    return user


# ============================================================
# 7. PATCH USER API - PARTIAL UPDATE
# PATCH /users/{user_id}
# AUTHENTICATION + AUTHORIZATION REQUIRED
# ============================================================

@user_router.patch(
    "/{user_id}",
    response_model=UserResponse
)
def patch_user_by_id(
    user_id: int,
    user_data: UserPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check ownership
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this user"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    updated_data = user_data.model_dump(
        exclude_unset=True
    )

    if not updated_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update"
        )

    for field, value in updated_data.items():
        setattr(user, field, value)

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
        )

    return user


# ============================================================
# 8. DELETE USER API
# DELETE /users/{user_id}
# AUTHENTICATION + AUTHORIZATION REQUIRED
# ============================================================

@user_router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check ownership
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this user"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    db.delete(user)
    db.commit()

    return None
