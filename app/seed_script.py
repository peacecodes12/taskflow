import os
import psycopg2
import uuid
import hashlib

from app.modules.auth.utils import hash_password

DB_URL = (
    f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)



def seed():
    if not DB_URL:
        raise ValueError("DB_WRITE_DSN is not set")

    conn = psycopg2.connect(DB_URL)
    conn.autocommit = True
    cur = conn.cursor()

    # Check if already seeded
    cur.execute("SELECT id FROM users WHERE email = %s", ("test@example.com",))
    if cur.fetchone():
        print("Seed already exists, skipping...")
        return

    user_id = str(uuid.uuid4())
    project_id = str(uuid.uuid4())

    cur.execute("""
        INSERT INTO users (id, name, email, password)
        VALUES (%s, %s, %s, %s)
    """, (
        user_id,
        "Test User",
        "test@example.com",
        hash_password("password123")
    ))

    cur.execute("""
        INSERT INTO projects (id, name, description, owner_id)
        VALUES (%s, %s, %s, %s)
    """, (
        project_id,
        "Test Project",
        "Demo project",
        user_id
    ))

    tasks = [
        ("Task 1", "todo"),
        ("Task 2", "in_progress"),
        ("Task 3", "done"),
    ]

    for title, status in tasks:
        cur.execute("""
            INSERT INTO tasks (id, title, status, project_id, assignee_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            str(uuid.uuid4()),
            title,
            status,
            project_id,
            user_id
        ))

    print("Seeding completed ✅")


if __name__ == "__main__":
    seed()