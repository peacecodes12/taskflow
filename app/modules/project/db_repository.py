from typing import Optional
import asyncpg



async def get_projects_for_user(
    conn: asyncpg.Connection,
    user_id: str,
    page: int = 1,
    limit: int = 10,
) -> list[asyncpg.Record]:
    """
    COUNT(*) OVER() gives total matching projects alongside each row —
    no separate count query needed.
    DISTINCT with window function requires a subquery so the window
    runs after DISTINCT deduplication.
    """
    offset = (page - 1) * limit
    return await conn.fetch(
        """
        SELECT *, COUNT(*) OVER() AS total_count
        FROM (
            SELECT DISTINCT p.id, p.name, p.description, p.owner_id, p.created_at
            FROM projects p
            LEFT JOIN tasks t ON t.project_id = p.id AND t.deleted_at IS NULL
            WHERE p.deleted_at IS NULL
              AND (p.owner_id = $1::uuid OR t.assignee_id = $1::uuid)
        ) sub
        ORDER BY created_at DESC
        LIMIT $2 OFFSET $3
        """,
        user_id,
        limit,
        offset,
    )


async def get_project_with_tasks(
    conn: asyncpg.Connection,
    project_id: str,
    user_id: str,
    page: int = 1,
    limit: int = 10,
) -> list[asyncpg.Record]:
    offset = (page - 1) * limit
    return await conn.fetch(
        """
        SELECT
            p.id          AS project_id,
            p.name        AS project_name,
            p.description AS project_description,
            p.owner_id,
            p.created_at  AS project_created_at,

            t.id          AS task_id,
            t.title       AS task_title,
            t.status      AS task_status,
            t.priority    AS task_priority,
            t.assignee_id,
            t.creator_id,
            t.due_date,
            t.created_at  AS task_created_at,
            t.updated_at  AS task_updated_at,

            -- window function: total tasks count without a second query
            COUNT(t.id) OVER() AS total_tasks
        FROM projects p
        LEFT JOIN tasks t
            ON t.project_id = p.id
           AND t.deleted_at IS NULL
        WHERE p.id = $1::uuid
          AND p.deleted_at IS NULL
          AND (
              p.owner_id = $2::uuid
              OR EXISTS (
                  SELECT 1 FROM tasks ta
                  WHERE ta.project_id = p.id
                    AND ta.assignee_id = $2::uuid
                    AND ta.deleted_at IS NULL
              )
          )
        ORDER BY t.created_at DESC
        LIMIT $3 OFFSET $4
        """,
        project_id,
        user_id,
        limit,
        offset,
    )


async def update_project_as_owner(
    conn: asyncpg.Connection,
    project_id: str,
    owner_id: str,
    name: Optional[str],
    description: Optional[str],
) -> Optional[asyncpg.Record]:
    """
    UPDATE with owner check in WHERE — single query.
    Returns None if project doesn't exist OR user is not the owner.
    Caller distinguishes the two cases with a separate existence check only if needed.
    """
    return await conn.fetchrow(
        """
        UPDATE projects
        SET name        = COALESCE($3, name),
            description = COALESCE($4, description)
        WHERE id = $1::uuid
          AND owner_id = $2::uuid
          AND deleted_at IS NULL
        RETURNING id, name, description, owner_id, created_at
        """,
        project_id, owner_id, name, description,
    )


async def soft_delete_project_as_owner(
    conn: asyncpg.Connection,
    project_id: str,
    owner_id: str,
) -> Optional[asyncpg.Record]:
    """
    Soft delete with owner check baked in — single query.
    Returns the deleted row if successful, None if not found or not owner.
    """
    return await conn.fetchrow(
        """
        UPDATE projects
        SET deleted_at = NOW(), is_active = FALSE
        WHERE id = $1::uuid
          AND owner_id = $2::uuid
          AND deleted_at IS NULL
        RETURNING id, owner_id
        """,
        project_id, owner_id,
    )


async def project_exists(conn: asyncpg.Connection, project_id: str) -> bool:
    """Used only to distinguish 404 vs 403 after a failed owner-check update."""
    row = await conn.fetchrow(
        "SELECT 1 FROM projects WHERE id = $1::uuid AND deleted_at IS NULL",
        project_id,
    )
    return row is not None

# hard delete not to be used in production 
# async def delete_project(conn: asyncpg.Connection, project_id: str) -> None: 
#     await conn.execute(
#         "DELETE FROM projects WHERE id = $1::uuid",
#         project_id,
#     )



async def get_tasks_for_project(conn: asyncpg.Connection, project_id: str) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT id, title, status, priority,
               project_id, assignee_id, creator_id, due_date, created_at, updated_at
        FROM tasks
        WHERE project_id = $1::uuid AND deleted_at IS NULL
        ORDER BY created_at DESC
        """,
        project_id,
    )

async def get_project_by_id(conn: asyncpg.Connection, project_id: str) -> Optional[asyncpg.Record]:
    """Used by update, delete and permission checks — returns project row only."""
    return await conn.fetchrow(
        """
        SELECT id, name, description, owner_id, created_at
        FROM projects
        WHERE id = $1::uuid AND deleted_at IS NULL
        """,
        project_id,
    )