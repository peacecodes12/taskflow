
from pydantic import BaseModel


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    created_at: str


class AuthOut(BaseModel):
    token: str
    # token_type: str = "bearer"
    user: UserOut