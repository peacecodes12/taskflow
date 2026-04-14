from datetime import date
from typing import Optional
from app.config.exceptions import ForbiddenException, NotFoundException
from app.models.tasks import TaskStatus
import asyncpg
from loguru import logger
from app.modules.project import db_repository as project_repo
from app.modules.tasks import db_repository as task_repo



def _fmt_task(row: asyncpg.Record) -> dict:
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "priority": row["priority"],
        "project_id": str(row["project_id"]),
        "assignee_id": str(row["assignee_id"]) if row["assignee_id"] else None,
        "creator_id": str(row["creator_id"]) if row["creator_id"] else None,
        "due_date": row["due_date"].isoformat() if row["due_date"] else None,
        "created_at": row["created_at"].isoformat(),
        "updated_at": row["updated_at"].isoformat(),
    }


async def list_tasks(
    pool: asyncpg.Pool,
    project_id: str,
    user_id: str,
    status: Optional[TaskStatus],
    assignee_id: Optional[str],
    page: int = 1,
    limit: int = 10,
) -> dict:
    async with pool.acquire() as conn:
        rows = await task_repo.get_tasks_for_project(
            conn, project_id, user_id, status, assignee_id, page, limit
        )

        if not rows:
            exists = await project_repo.project_exists(conn, project_id)
            raise NotFoundException("Project") if not exists else ForbiddenException()


    total = rows[0]["total_count"] if rows else 0
    total_pages = max(1, -(-total // limit))

    return {
        "tasks": [_fmt_task(r) for r in rows],
        "pagination": {
            "total": total,
            "page": page,
            "page_size": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        },
    }


async def create_task(
    pool: asyncpg.Pool,
    project_id: str,
    user_id: str,
    title: str,
    description: Optional[str],
    status: str,
    priority: str,
    assignee_id: Optional[str],
    due_date: Optional[date],
) -> dict:
    async with pool.acquire() as conn:
        row = await task_repo.create_task(
            conn,
            title=title,
            description=description,
            status=status,
            priority=priority,
            project_id=project_id,
            assignee_id=assignee_id,
            creator_id=user_id,
            due_date=due_date,
        )

        if row is None:
            # INSERT WHERE EXISTS returned nothing — project doesn't exist or is deleted
            raise NotFoundException("Project")

    logger.info("Task created", task_id=str(row["id"]), project_id=project_id, user_id=user_id)
    return _fmt_task(row)


async def update_task(
    pool: asyncpg.Pool,
    task_id: str,
    user_id: str,
    title: Optional[str],
    description: Optional[str],
    status: Optional[str],
    priority: Optional[str],
    assignee_id: Optional[str],
    due_date: Optional[date],
) -> dict:
    async with pool.acquire() as conn:
        updated = await task_repo.update_task_as_owner_or_assignee(
            conn,
            task_id=task_id,
            user_id=user_id,
            title=title,
            description=description,
            status=status,
            priority=priority,
            assignee_id=assignee_id,
            due_date=due_date,
        )

        if updated is None:
            exists = await task_repo.task_exists(conn, task_id)
            raise NotFoundException("Task") if not exists else ForbiddenException()

    logger.info("Task updated", task_id=task_id, user_id=user_id)
    return _fmt_task(updated)


async def delete_task(pool: asyncpg.Pool, task_id: str, user_id: str) -> None:
    async with pool.acquire() as conn:
        deleted = await task_repo.soft_delete_task_as_owner_or_creator(
            conn, task_id, user_id
        )

        if deleted is None:
            exists = await task_repo.task_exists(conn, task_id)
            raise NotFoundException("Task") if not exists else ForbiddenException()

    logger.info("Task soft deleted", task_id=task_id, user_id=user_id)


async def get_project_stats(
    pool: asyncpg.Pool,
    project_id: str,
    user_id: str,
) -> dict:
    async with pool.acquire() as conn:
        project = await project_repo.get_project_by_id(conn, project_id)
        if not project:
            raise NotFoundException("Project")
 
        # Owner always has access — skip the assignee check
        if str(project["owner_id"]) != user_id:
            member_check = await conn.fetchrow(
                """
                SELECT 1 FROM tasks
                WHERE project_id = $1::uuid
                  AND assignee_id = $2::uuid
                  AND deleted_at IS NULL
                LIMIT 1
                """,
                project_id,
                user_id,
            )
            if not member_check:
                raise ForbiddenException()
 
        by_status   = await task_repo.get_task_count_by_status(conn, project_id)
        by_assignee = await task_repo.get_task_count_by_assignee(conn, project_id)
 
    return {
        "by_status": by_status,
        "by_assignee": by_assignee,
    }
 