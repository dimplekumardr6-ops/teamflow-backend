# ============================================================
# 1. IMPORTS
# ============================================================

from pwdlib import PasswordHash
import jwt
from datetime import datetime, timedelta, timezone
import os
from dotenv import load_dotenv


# ============================================================
# 2. JWT CONFIGURATION
# ============================================================

# Load environment variables from .env
load_dotenv()

# Retrieve secret key from environment
SECRET_KEY = os.getenv("SECRET_KEY")

# Ensure secret key is configured
if not SECRET_KEY:
    raise ValueError("SECRET_KEY is not configured")

# JWT signing algorithm
ALGORITHM = os.getenv("ALGORITHM")

# Access token validity duration
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)


# ============================================================
# 3. PASSWORD HASHING CONFIGURATION
# ============================================================

# Create a password hashing object using the recommended algorithm
password_hash = PasswordHash.recommended()


# ============================================================
# 4. HASH PASSWORD
# ============================================================

# Convert the original password into a secure hash
def hash_password(password: str):
    return password_hash.hash(password)


# ============================================================
# 5. VERIFY PASSWORD
# ============================================================

# Verify the entered password against the stored password hash
def verify_password(password: str, hashed_password: str):
    return password_hash.verify(password, hashed_password)


# ============================================================
# 6. CREATE JWT ACCESS TOKEN
# ============================================================

# Generate a JWT access token for the authenticated user
def create_access_token(user_id: int):

    # JWT payload containing user identification and expiration
    payload = {
        # Subject claim identifies the user
        "sub": str(user_id),

        # Expiration claim: token expires after the configured duration
        "exp": datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
    }

    # Encode the payload and sign it using the secret key
    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    # Return the generated JWT string
    return token

# ============================================================
# 7. VERIFY JWT ACCESS TOKEN
# ============================================================

# Verify JWT signature and expiration, then return its payload
def verify_access_token(token: str):

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    return payload