from app.config.dependencies import ReadPool, WritePool
from app.config.responses import success_response
from app.modules.project import service
from fastapi.responses import JSONResponse, Response
from app.modules.project.validator.request_dto import CreateProjectRequest, UpdateProjectRequest


async def list_projects(pool: ReadPool, current_user: dict, page: int = 1, limit: int = 10):
    data = await service.list_projects(pool, str(current_user["id"]), page, limit)
    return JSONResponse(status_code=200, content=data)


async def get_project(project_id: str, pool: ReadPool, current_user: dict, page: int = 1, limit: int = 10):
    data = await service.get_project_with_tasks(pool, project_id, str(current_user["id"]), page, limit)
    return JSONResponse(status_code=200, content=data)


async def create_project(body: CreateProjectRequest, pool: WritePool, current_user: dict):
    data = await service.create_project(
        pool=pool,
        name=body.name,
        description=body.description,
        owner_id=str(current_user["id"]),
    )
    return JSONResponse(status_code=201, content=data)


async def update_project(project_id: str, body: UpdateProjectRequest, pool: WritePool, current_user: dict):
    data = await service.update_project(
        pool=pool,
        project_id=project_id,
        user_id=str(current_user["id"]),
        name=body.name,
        description=body.description,
    )
    return JSONResponse(status_code=200, content=data)


async def delete_project(project_id: str, pool: WritePool, current_user: dict):
    await service.delete_project(pool, project_id, str(current_user["id"]))
    return Response(status_code=204)

