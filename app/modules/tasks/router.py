from typing import Optional
import uuid
from fastapi import APIRouter, Query

from app.config.dependencies import CurrentUser, ReadPool, WritePool
from app.models.tasks import TaskStatus
from app.modules.tasks import controller
from app.modules.tasks.validator.request_dto import CreateTaskRequest, UpdateTaskRequest


router = APIRouter(tags=["Tasks"])


@router.get("/projects/{project_id}/tasks")
async def list_tasks(
    project_id: uuid.UUID,
    pool: ReadPool,
    current_user: CurrentUser,
    status: Optional[TaskStatus] = Query(default=None, description="Filter: todo | in_progress | done"),
    assignee_id: Optional[uuid.UUID] = Query(default=None, description="Filter by assignee UUID"),
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=10, ge=1, description="Tasks per page"),
):
    return await controller.list_tasks(str(project_id), pool, current_user, status, assignee_id, page, limit)


@router.post("/projects/{project_id}/tasks", status_code=201)
async def create_task(
    project_id: uuid.UUID,
    body: CreateTaskRequest,
    pool: WritePool,
    current_user: CurrentUser,
):
    return await controller.create_task(str(project_id), body, pool, current_user)


@router.get("/projects/{project_id}/stats")
async def get_project_stats(
    project_id: uuid.UUID,
    pool: ReadPool,
    current_user: CurrentUser,
):
    return await controller.get_project_stats(pool, current_user, str(project_id))


@router.patch("/tasks/{task_id}")
async def update_task(
    task_id: uuid.UUID,
    body: UpdateTaskRequest,
    pool: WritePool,
    current_user: CurrentUser,
):
    return await controller.update_task(str(task_id), body, pool, current_user)


@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: uuid.UUID,
    pool: WritePool,
    current_user: CurrentUser,
):
    return await controller.delete_task(str(task_id), pool, current_user)