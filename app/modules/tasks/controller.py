from typing import Optional
from fastapi import Response
from fastapi.responses import JSONResponse
from app.config.dependencies import ReadPool, WritePool
from app.config.responses import success_response
from app.modules.tasks import service
from app.modules.tasks.validator.request_dto import CreateTaskRequest, UpdateTaskRequest



async def list_tasks(
    project_id: str,
    pool: ReadPool,
    current_user: dict,
    status: Optional[str] = None,
    assignee_id: Optional[str] = None,
    page: int = 1,
    limit: int = 10,
):
    data = await service.list_tasks(
        pool=pool,
        project_id=project_id,
        user_id=str(current_user["id"]),
        status=status,
        assignee_id=assignee_id,
        page=page,
        limit=limit,
    )
    return JSONResponse(status_code=200, content=data)


async def create_task(
    project_id: str,
    body: CreateTaskRequest,
    pool: WritePool,
    current_user: dict,
):
    data = await service.create_task(
        pool=pool,
        project_id=project_id,
        user_id=str(current_user["id"]),
        title=body.title,
        description=body.description,
        status=body.status.value,
        priority=body.priority.value,
        assignee_id=body.assignee_id,
        due_date=body.due_date,
    )
    return JSONResponse(status_code=201, content=data)


async def update_task(
    task_id: str,
    body: UpdateTaskRequest,
    pool: WritePool,
    current_user: dict,
):
    data = await service.update_task(
        pool=pool,
        task_id=task_id,
        user_id=str(current_user["id"]),
        title=body.title,
        description=body.description,
        status=body.status.value if body.status else None,
        priority=body.priority.value if body.priority else None,
        assignee_id=body.assignee_id,
        due_date=body.due_date,
    )
    return JSONResponse(status_code=200, content=data)


async def delete_task(task_id: str, pool: WritePool, current_user: dict):
    await service.delete_task(pool, task_id, str(current_user["id"]))
    return Response(status_code=204)



async def get_project_stats(pool: ReadPool, current_user: dict, project_id: str):
    stats = await service.get_project_stats(
        pool=pool,
        project_id=project_id,
        user_id=str(current_user["id"]),
    )
    return JSONResponse(
        status_code=200,
        content={
            "project_id": project_id,
            "stats": stats,
        },
    )