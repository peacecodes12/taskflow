"""add triggers on update and is_active changes

Revision ID: 002
Revises: 001
Create Date: 2026-04-14
"""

from alembic import op

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None

def upgrade() -> None:
    # ── functions ────────────────────────────────────────────────
    op.execute("""
    CREATE OR REPLACE FUNCTION set_updated_at()
    RETURNS TRIGGER AS $$
    BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
    END;
    $$ LANGUAGE plpgsql
    """)

    op.execute("""
        CREATE OR REPLACE FUNCTION set_deleted_at()
        RETURNS TRIGGER AS $$
        BEGIN
            -- TRUE → FALSE (soft delete)
            IF OLD.is_active = TRUE AND NEW.is_active = FALSE THEN
                NEW.deleted_at = NOW();
            END IF;

            -- FALSE → TRUE (restore)
            IF OLD.is_active = FALSE AND NEW.is_active = TRUE THEN
                NEW.deleted_at = NULL;
            END IF;

            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)

    # ── updated_at triggers ──────────────────────────────────────
    op.execute("""
        CREATE TRIGGER trg_users_updated_at
        BEFORE UPDATE ON users
        FOR EACH ROW
        EXECUTE FUNCTION set_updated_at()
    """)

    op.execute("""
        CREATE TRIGGER trg_projects_updated_at
        BEFORE UPDATE ON projects
        FOR EACH ROW
        EXECUTE FUNCTION set_updated_at()
    """)

    op.execute("""
        CREATE TRIGGER trg_tasks_updated_at
        BEFORE UPDATE ON tasks
        FOR EACH ROW
        EXECUTE FUNCTION set_updated_at()
    """)

    # ── deleted_at triggers ──────────────────────────────────────
    op.execute("""
        CREATE TRIGGER trg_users_deleted_at
        BEFORE UPDATE ON users
        FOR EACH ROW
        EXECUTE FUNCTION set_deleted_at()
    """)

    op.execute("""
        CREATE TRIGGER trg_projects_deleted_at
        BEFORE UPDATE ON projects
        FOR EACH ROW
        EXECUTE FUNCTION set_deleted_at()
    """)

    op.execute("""
        CREATE TRIGGER trg_tasks_deleted_at
        BEFORE UPDATE ON tasks
        FOR EACH ROW
        EXECUTE FUNCTION set_deleted_at()
    """)

def downgrade() -> None:
    # drop triggers first
    op.execute("DROP TRIGGER IF EXISTS trg_tasks_deleted_at ON tasks")
    op.execute("DROP TRIGGER IF EXISTS trg_projects_deleted_at ON projects")
    op.execute("DROP TRIGGER IF EXISTS trg_users_deleted_at ON users")

    op.execute("DROP TRIGGER IF EXISTS trg_tasks_updated_at ON tasks")
    op.execute("DROP TRIGGER IF EXISTS trg_projects_updated_at ON projects")
    op.execute("DROP TRIGGER IF EXISTS trg_users_updated_at ON users")

    # drop functions
    op.execute("DROP FUNCTION IF EXISTS set_deleted_at")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at")

