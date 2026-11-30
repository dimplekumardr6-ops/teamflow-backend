# ============================================================
# 1. IMPORTS
# ============================================================

from fastapi import Depends,HTTPException,status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import verify_access_token
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.models.user import User
import jwt
# ============================================================
# 2. HTTP BEARER CONFIGURATION
# ============================================================

# Extract Bearer token from Authorization header
bearer_scheme = HTTPBearer()

# ============================================================
# 3. EXTRACT AND VERIFY JWT TOKEN
# ============================================================

def get_current_payload(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):

    # Extract JWT string
    token = credentials.credentials

    # Verify JWT and retrieve payload
    try:
        payload = verify_access_token(token)

    except jwt.InvalidTokenError:
        raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token"
    )

    return payload

# ============================================================
# 4. GET CURRENT AUTHENTICATED USER
# ============================================================

def get_current_user(
    payload: dict = Depends(get_current_payload),
    db: Session = Depends(get_db)
):

    # Extract user ID from JWT payload
    user_id = int(payload["sub"])

    # Find user in database using primary key
    user = db.get(User, user_id)

    # Check whether user exists
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # Return authenticated User object
    return user