from pydantic import BaseModel,EmailStr,ConfigDict,Field,field_validator

# class UserCreate(BaseModel):
#     name:str
#     email:EmailStr
#     password: str = Field(min_length=8)

# ============================================================
# USER RESPONSE SCHEMA
# ============================================================

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# USER UPDATE SCHEMA (PUT)
# ============================================================

class UserUpdate(BaseModel):
    name: str
    email: EmailStr


# ============================================================
# USER PATCH SCHEMA
# ============================================================

class UserPatch(BaseModel):
    name: str | None = None
    email: EmailStr | None = None


# ============================================================
# PASSWORD CHANGE SCHEMA
# ============================================================

class PasswordChange(BaseModel):
    current_password: str
    new_password:str=Field(min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, password: str):

        if not any(char.isupper() for char in password):
            raise ValueError("Password must contain an uppercase letter")

        if not any(char.islower() for char in password):
            raise ValueError("Password must contain a lowercase letter")

        if not any(char.isdigit() for char in password):
            raise ValueError("Password must contain a number")

        if not any(not char.isalnum() for char in password):
            raise ValueError("Password must contain a special character")

        return password