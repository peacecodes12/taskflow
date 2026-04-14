from app.config.dependencies import ReadPool, WritePool
from app.modules.auth import controller
from fastapi import APIRouter, Depends

from app.modules.auth.validator.auth_request_dto import LoginRequest, RegisterRequest


router = APIRouter(prefix="", tags=["Auth"])


@router.post("/register", status_code=201)
async def register(body: RegisterRequest, pool: WritePool):
    return await controller.register(body, pool)


@router.post("/login")
async def login(body: LoginRequest, pool: ReadPool):
    return await controller.login(body, pool)