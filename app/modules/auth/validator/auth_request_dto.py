import re

from pydantic import BaseModel, EmailStr, field_validator


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name must not be blank")
        
        # Only letters and spaces allowed
        if not re.fullmatch(r"[A-Za-z ]+", v):
            raise ValueError("Name must contain only letters and spaces (no numbers or special characters)")
        
        return v

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        pattern = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
        
        if not re.fullmatch(pattern, v):
            raise ValueError(
                "Password must be at least 8 characters long and include uppercase, lowercase, number, and special character"
            )
        
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        pattern = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
        
        if not re.fullmatch(pattern, v):
            raise ValueError(
                "Password must be at least 8 characters long and include uppercase, lowercase, number, and special character"
            )
        
        return v

