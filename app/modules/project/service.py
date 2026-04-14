from typing import Optional
from app.config.exceptions import ForbiddenException, NotFoundException
import asyncpg
from loguru import logger

from app.modules.project import db_repository as repo
from app.modules.tasks import db_repository as task_repo

def _fmt_project(row: asyncpg.Record) -> dict:
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "description": row["description"],
        "owner_id": str(row["owner_id"]),
        "created_at": row["created_at"].isoformat(),
    }


def _fmt_task_nested(row: asyncpg.Record) -> dict:
    return {
        "id": str(row["task_id"]),
        "title": row["task_title"],
        "status": row["task_status"],
        "priority": row["task_priority"],
        "assignee_id": str(row["assignee_id"]) if row["assignee_id"] else None,
        "creator_id": str(row["creator_id"]) if row["creator_id"] else None,
        "due_date": row["due_date"].isoformat() if row["due_date"] else None,
        "created_at": row["task_created_at"].isoformat(),
        "updated_at": row["task_updated_at"].isoformat(),
    }

async def list_projects(
    pool: asyncpg.Pool,
    user_id: str,
    page: int = 1,
    limit: int = 10,
) -> dict:
    async with pool.acquire() as conn:
        rows = await repo.get_projects_for_user(conn, user_id, page, limit)
 
    total = rows[0]["total_count"] if rows else 0
    total_pages = max(1, -(-total // limit))
 
    return {
        "projects": [_fmt_project(r) for r in rows],
        "pagination": {
            "total": total,
            "page": page,
            "page_size": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        },
        "message":"Fetched projects successfully"
    }


async def get_project_with_tasks(
    pool: asyncpg.Pool,
    project_id: str,
    user_id: str,
    page: int = 1,
    limit: int = 10,
) -> dict:
    async with pool.acquire() as conn:
        rows = await repo.get_project_with_tasks(conn, project_id, user_id, page, limit)

        if not rows:
            exists = await repo.project_exists(conn, project_id)
            raise NotFoundException("Project") if not exists else ForbiddenException()

    first = rows[0]

    total = first["total_tasks"] if first["task_id"] is not None else 0
    total_pages = max(1, -(-total // limit))  # ceiling division

    return {
        "id": str(first["project_id"]),
        "name": first["project_name"],
        "description": first["project_description"],
        "owner_id": str(first["owner_id"]),
        "created_at": first["project_created_at"].isoformat(),
        "tasks": [_fmt_task_nested(r) for r in rows if r["task_id"] is not None],
        "pagination": {
            "total": total,
            "page": page,
            "page_size": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        },
         "message":"Fetched projects and tasks successfully"
    }


async def create_project(
    pool: asyncpg.Pool,
    name: str,
    description: Optional[str],
    owner_id: str,
) -> dict:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO projects (name, description, owner_id)
            VALUES ($1, $2, $3::uuid)
            RETURNING id, name, description, owner_id, created_at
            """,
            name, description, owner_id,
        )
    logger.info("Project created", project_id=str(row["id"]), owner_id=owner_id)
    return _fmt_project(row)


async def update_project(
    pool: asyncpg.Pool,
    project_id: str,
    user_id: str,
    name: Optional[str],
    description: Optional[str],
) -> dict:
    async with pool.acquire() as conn:
        updated = await repo.update_project_as_owner(conn, project_id, user_id, name, description)

        if updated is None:
            # One query returned nothing — could be 404 or 403.
            # We need to tell the caller which one.
            exists = await repo.project_exists(conn, project_id)
            raise NotFoundException("Project") if not exists else ForbiddenException()

    logger.info("Project updated", project_id=project_id, user_id=user_id)
    return _fmt_project(updated)


async def delete_project(pool: asyncpg.Pool, project_id: str, user_id: str) -> None:
    async with pool.acquire() as conn:
        async with conn.transaction():
            deleted = await repo.soft_delete_project_as_owner(conn, project_id, user_id)

            if deleted is None:
                exists = await repo.project_exists(conn, project_id)
                raise NotFoundException("Project") if not exists else ForbiddenException()

            await task_repo.soft_delete_tasks_by_project(conn, project_id)

    logger.info("Project soft deleted", project_id=project_id, user_id=user_id)

# hard delete
# async def delete_project(pool: asyncpg.Pool, project_id: str, user_id: str) -> None:
#     async with pool.acquire() as conn:
#         project = await repo.get_project_by_id(conn, project_id)
#         if not project:
#             raise NotFoundException("Project")
#         if str(project["owner_id"]) != user_id:
#             raise ForbiddenException()

#         await repo.delete_project(conn, project_id)

#     logger.info("Project deleted", project_id=project_id, user_id=user_id)

