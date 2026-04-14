from datetime import date
from typing import Optional
import asyncpg


async def get_tasks_for_project(
    conn: asyncpg.Connection,
    project_id: str,
    user_id: str,
    status: Optional[str] = None,
    assignee_id: Optional[str] = None,
    page: int = 1,
    limit: int = 10,
) -> list[asyncpg.Record]:
    offset = (page - 1) * limit

    conditions = ["t.project_id = $1::uuid", "t.deleted_at IS NULL"]
    params: list = [project_id]
    idx = 2

    if status:
        conditions.append(f"t.status = ${idx}::task_status")
        params.append(status)
        idx += 1

    if assignee_id:
        conditions.append(f"t.assignee_id = ${idx}::uuid")
        params.append(assignee_id)
        idx += 1

    # user_id, limit, offset always appended last — in that order
    params.append(user_id)
    user_idx = idx
    idx += 1

    params.append(limit)
    limit_idx = idx
    idx += 1

    params.append(offset)
    offset_idx = idx

    where_clause = " AND ".join(conditions)

    return await conn.fetch(
        f"""
        SELECT t.id, t.title, t.description, t.status, t.priority,
               t.project_id, t.assignee_id, t.creator_id,
               t.due_date, t.created_at, t.updated_at,
               COUNT(*) OVER() AS total_count
        FROM tasks t
        JOIN projects p ON p.id = t.project_id AND p.deleted_at IS NULL
        WHERE {where_clause}
          AND (
              p.owner_id = ${user_idx}::uuid
              OR EXISTS (
                  SELECT 1 FROM tasks ta
                  WHERE ta.project_id = $1::uuid
                    AND ta.assignee_id = ${user_idx}::uuid
                    AND ta.deleted_at IS NULL
              )
          )
        ORDER BY t.created_at DESC
        LIMIT ${limit_idx} OFFSET ${offset_idx}
        """,
        *params,
    )


async def get_task_by_id(conn: asyncpg.Connection, task_id: str) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        """
        SELECT id, title, description, status, priority,
               project_id, assignee_id, creator_id,
               due_date, created_at, updated_at
        FROM tasks
        WHERE id = $1::uuid AND deleted_at IS NULL
        """,
        task_id,
    )


async def create_task(
    conn: asyncpg.Connection,
    title: str,
    description: Optional[str],
    status: str,
    priority: str,
    project_id: str,
    assignee_id: Optional[str],
    creator_id: str,
    due_date: Optional[date],
) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        """
        INSERT INTO tasks (title, description, status, priority, project_id, assignee_id, creator_id, due_date)
        SELECT $1, $2, $3::task_status, $4::task_priority, $5::uuid, $6::uuid, $7::uuid, $8::date
        WHERE EXISTS (
            SELECT 1 FROM projects
            WHERE id = $5::uuid
              AND deleted_at IS NULL
        )
        RETURNING id, title, description, status, priority,
                  project_id, assignee_id, creator_id, due_date, created_at, updated_at
        """,
        title, description, status, priority, project_id, assignee_id, creator_id, due_date,
    )


async def update_task_as_owner_or_assignee(
    conn: asyncpg.Connection,
    task_id: str,
    user_id: str,
    title: Optional[str],
    description: Optional[str],
    status: Optional[str],
    priority: Optional[str],
    assignee_id: Optional[str],
    due_date: Optional[date],
) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        """
        UPDATE tasks t
        SET title       = COALESCE($3,                t.title),
            description = COALESCE($4,                t.description),
            status      = COALESCE($5::task_status,   t.status),
            priority    = COALESCE($6::task_priority, t.priority),
            assignee_id = COALESCE($7::uuid,          t.assignee_id),
            due_date    = COALESCE($8::date,          t.due_date)
        FROM projects p
        WHERE t.id = $1::uuid
          AND t.deleted_at IS NULL
          AND p.id = t.project_id
          AND p.deleted_at IS NULL
          AND (p.owner_id = $2::uuid OR t.assignee_id = $2::uuid OR t.creator_id =  $2::uuid)
        RETURNING t.id, t.title, t.description, t.status, t.priority,
                  t.project_id, t.assignee_id, t.creator_id,
                  t.due_date, t.created_at, t.updated_at
        """,
        task_id, user_id,
        title, description, status, priority, assignee_id, due_date,
    )


async def soft_delete_task_as_owner_or_creator(
    conn: asyncpg.Connection,
    task_id: str,
    user_id: str,
) -> Optional[asyncpg.Record]:
    """
    Soft delete with permission check via JOIN — single round trip.
    User must be project owner OR task creator.
    Returns None if not found, already deleted, or no permission.
    """
    return await conn.fetchrow(
        """
        UPDATE tasks t
        SET deleted_at = NOW(), is_active = FALSE
        FROM projects p
        WHERE t.id = $1::uuid
          AND t.deleted_at IS NULL
          AND p.id = t.project_id
          AND p.deleted_at IS NULL
          AND (p.owner_id = $2::uuid OR t.creator_id = $2::uuid)
        RETURNING t.id, t.project_id
        """,
        task_id, user_id,
    )


async def task_exists(conn: asyncpg.Connection, task_id: str) -> bool:
    """Used only to distinguish 404 vs 403 after a failed permission-check query."""
    row = await conn.fetchrow(
        "SELECT 1 FROM tasks WHERE id = $1::uuid AND deleted_at IS NULL",
        task_id,
    )
    return row is not None


async def soft_delete_tasks_by_project(conn: asyncpg.Connection, project_id: str) -> None:
    await conn.execute(
        """
        UPDATE tasks
        SET deleted_at = NOW(), is_active = FALSE
        WHERE project_id = $1::uuid AND deleted_at IS NULL
        """,
        project_id,
    )


async def get_task_count_by_status(
    conn: asyncpg.Connection,
    project_id: str,
) -> dict:
    """Returns { "todo": 3, "in_progress": 2, "done": 5 }"""
    rows = await conn.fetch(
        """
        SELECT status, COUNT(*) AS count
        FROM tasks
        WHERE project_id = $1::uuid
          AND deleted_at IS NULL
        GROUP BY status
        """,
        project_id,
    )
    return {row["status"]: row["count"] for row in rows}
 
 
async def get_task_count_by_assignee(
    conn: asyncpg.Connection,
    project_id: str,
) -> list[dict]:
    """Returns [{ assignee_id, count }] ordered by count desc."""
    rows = await conn.fetch(
        """
        SELECT assignee_id, COUNT(*) AS count
        FROM tasks
        WHERE project_id = $1::uuid
          AND deleted_at IS NULL
        GROUP BY assignee_id
        ORDER BY count DESC
        """,
        project_id,
    )
    return [
        {
            "assignee_id": str(row["assignee_id"]) if row["assignee_id"] else None,
            "count": row["count"],
        }
        for row in rows
    ]