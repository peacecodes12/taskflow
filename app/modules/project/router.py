import uuid

from fastapi import APIRouter, Query

from app.config.dependencies import CurrentUser, ReadPool, WritePool
from app.modules.project import controller
from app.modules.project.validator.request_dto import CreateProjectRequest, UpdateProjectRequest

router = APIRouter(prefix="", tags=["Projects"])



@router.get("")
async def list_projects(
    pool: ReadPool,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=10, ge=1, description="Projects per page"),
):
    return await controller.list_projects(pool, current_user, page, limit)


@router.post("", status_code=201)
async def create_project(body: CreateProjectRequest, pool: WritePool, current_user: CurrentUser):
    return await controller.create_project(body, pool, current_user)


@router.get("/{project_id}")
async def get_project(
    project_id: uuid.UUID,
    pool: ReadPool,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=10, ge=1, description="Tasks per page"),
):
    return await controller.get_project(str(project_id), pool, current_user, page, limit)


@router.patch("/{project_id}")
async def update_project(project_id: uuid.UUID, body: UpdateProjectRequest, pool: WritePool, current_user: CurrentUser):
    return await controller.update_project(str(project_id), body, pool, current_user)


@router.delete("/{project_id}")
async def delete_project(project_id: uuid.UUID, pool: WritePool, current_user: CurrentUser):
    return await controller.delete_project(str(project_id), pool, current_user)
