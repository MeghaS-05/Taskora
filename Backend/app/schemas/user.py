
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import Optional


# Registration request
class UserCreate(BaseModel):

    name: str = Field(
        ...,
        min_length=2,
        max_length=50
    )

    email: EmailStr

    password: str = Field(
        ...,
        min_length=8,
        max_length=72
    )


# Login request
class UserLogin(BaseModel):

    email: EmailStr

    password: str = Field(
        ...,
        min_length=1,
        max_length=72
    )


# Profile update request
class UserProfileUpdate(BaseModel):

    name: str = Field(
        ...,
        min_length=2,
        max_length=50
    )


# Password change request
class PasswordChange(BaseModel):

    current_password: str = Field(
        ...,
        min_length=1,
        max_length=72
    )

    new_password: str = Field(
        ...,
        min_length=8,
        max_length=72
    )


# Public user response
class UserResponse(BaseModel):

    id: str
    name: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)
