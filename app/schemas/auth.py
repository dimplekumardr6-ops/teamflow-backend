
# ============================================================
# 1. IMPORTS
# ============================================================

from pydantic import BaseModel, field_validator, EmailStr, Field, ConfigDict


# ============================================================
# 2. USER REGISTRATION REQUEST SCHEMA
# ============================================================

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)

    # --------------------------------------------------------
    # 2.1 PASSWORD VALIDATION
    # --------------------------------------------------------

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str):

        # Check whether password contains at least one uppercase letter
        if not any(char.isupper() for char in password):
            raise ValueError("Password must contain an uppercase letter")

        # Check whether password contains at least one lowercase letter
        if not any(char.islower() for char in password):
            raise ValueError("Password must contain a lowercase letter")

        # Check whether password contains at least one digit
        if not any(char.isdigit() for char in password):
            raise ValueError("Password must contain a number")

        # Check whether password contains at least one special character
        if not any(not char.isalnum() for char in password):
            raise ValueError("Password must contain a special character")

        # Return the password after successful validation
        return password


# ============================================================
# 3. USER REGISTRATION RESPONSE SCHEMA
# ============================================================

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr

    # Allow Pydantic to read values from SQLAlchemy object attributes
    model_config = ConfigDict(from_attributes=True)

# ============================================================
# 4. USER LOGIN REQUEST SCHEMA
# ============================================================

class UserLogin(BaseModel):

    # User's registered email address
    email: EmailStr

    # Password submitted during login
    password: str