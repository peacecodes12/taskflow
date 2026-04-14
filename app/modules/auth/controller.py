from fastapi.responses import JSONResponse

from app.config.dependencies import ReadPool, WritePool

from app.config.responses import success_response
from app.modules.auth import service
from app.modules.auth.validator.auth_request_dto import LoginRequest, RegisterRequest



async def register(request: RegisterRequest, pool: WritePool):
    data = await service.register_user(
        pool=pool,
        name=request.name,
        email=request.email,
        password=request.password,
    )
    return JSONResponse(status_code=201, content=data)

async def login(request: LoginRequest, pool: ReadPool):
    data = await service.login_user(
        pool=pool,
        email=request.email,
        password=request.password,
    )
    return JSONResponse(status_code=200, content=data)