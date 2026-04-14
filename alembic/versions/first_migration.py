"""initial schema for users, projects and tasks 

Revision ID: 001
Revises:
Create Date: 2026-04-14
"""

from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # ── users ────────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE users (
            id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name       VARCHAR(255) NOT NULL,
            email      VARCHAR(255) NOT NULL,
            password   VARCHAR(255) NOT NULL,

            is_active  BOOLEAN NOT NULL DEFAULT TRUE,
            deleted_at TIMESTAMPTZ,

            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)

    op.execute("""
        CREATE UNIQUE INDEX uq_users_email_active
        ON users(email)
        WHERE is_active = TRUE
    """)

    # ── projects ─────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE projects (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name        VARCHAR(255) NOT NULL,
            description TEXT,
            owner_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

            is_active  BOOLEAN NOT NULL DEFAULT TRUE,
            deleted_at TIMESTAMPTZ,

            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)

    op.execute("""
        CREATE INDEX idx_projects_owner_active
        ON projects(owner_id)
        WHERE is_active = TRUE
    """)

    # ── enums ────────────────────────────────────────────────────
    op.execute("CREATE TYPE task_status AS ENUM ('todo', 'in_progress', 'done')")
    op.execute("CREATE TYPE task_priority AS ENUM ('low', 'medium', 'high')")

    # ── tasks ────────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE tasks (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            title       VARCHAR(255) NOT NULL,
            description TEXT,
            status      task_status NOT NULL DEFAULT 'todo',
            priority    task_priority NOT NULL DEFAULT 'medium',
            project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            assignee_id UUID REFERENCES users(id) ON DELETE SET NULL,
            creator_id  UUID REFERENCES users(id) ON DELETE SET NULL,
            due_date    DATE,

            is_active  BOOLEAN NOT NULL DEFAULT TRUE,
            deleted_at TIMESTAMPTZ,

            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)

    op.execute("""
        CREATE INDEX idx_tasks_project_active
        ON tasks(project_id)
        WHERE is_active = TRUE
    """)

    op.execute("""
        CREATE INDEX idx_tasks_assignee_active
        ON tasks(assignee_id)
        WHERE is_active = TRUE
    """)

    op.execute("""
        CREATE INDEX idx_tasks_status_active
        ON tasks(status)
        WHERE is_active = TRUE
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS tasks")
    op.execute("DROP TABLE IF EXISTS projects")
    op.execute("DROP TABLE IF EXISTS users")


    op.execute("DROP TYPE IF EXISTS task_priority")
    op.execute("DROP TYPE IF EXISTS task_status")

    op.execute('DROP EXTENSION IF EXISTS "pgcrypto"')

