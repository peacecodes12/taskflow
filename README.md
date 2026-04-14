# TaskFlow API

A production-ready task management REST API built with **FastAPI**, **asyncpg**, and **PostgreSQL**.

---

## 1. Overview

TaskFlow is a task management backend that allows users to register, log in, create projects, add tasks to those projects, and assign tasks to other users.

### What it does
- **Auth** — Register and login with JWT access tokens (24-hour expiry, HS256)
- **Projects** — Create, list, update, and soft-delete projects with paginated responses
- **Tasks** — Create, list (with filters), update, and soft-delete tasks with paginated responses
- **Stats** — Per-project task breakdown by status and assignee
- **Soft delete** — Nothing is hard deleted; `deleted_at` timestamp marks records as gone

### Tech Stack

| Concern | Choice |
|---|---|
| Framework | FastAPI (async, Python 3.12) |
| Database | PostgreSQL 16 |
| DB Driver | asyncpg — async, no ORM |
| Migrations | Alembic with raw SQL (`op.execute`) |
| Auth | JWT via `python-jose`, bcrypt via `passlib` |
| Logging | Loguru — structured JSON in prod, pretty in dev |
| Container | Docker multi-stage build |
| Config | `pydantic-settings` — all config from environment |

---

## 2. Architecture Decisions

### Layered architecture — 4 layers per domain

Every domain (auth, projects, tasks) follows the same structure:

```
router.py → controller.py → service.py → repository.py
```

- **Router** — route registration only, no logic
- **Controller** — HTTP concerns: parse request, call service, return response. Knows about `Request`/`Response`, nothing else
- **Service** — business logic and authorization checks (is this user the owner? can they delete this?)
- **Repository** — raw SQL only, returns `asyncpg.Record`, zero business logic

This separation means each layer is independently testable. The service layer has no knowledge of HTTP. The repository has no knowledge of permissions.

### Raw SQL over ORM

asyncpg with raw SQL was chosen over SQLAlchemy ORM deliberately:

- Every query that hits the DB is explicit and readable — no hidden N+1, no lazy loading surprises
- asyncpg is the fastest PostgreSQL driver for Python; SQLAlchemy's async ORM adds overhead and complexity on top
- SQLAlchemy models are still used as the **structural definition** of the schema (column types, constraints, relationships) without using them for queries — best of both worlds

### Single-query pattern — permission checks baked into SQL

Rather than fetching a record first and then checking permissions in Python (2 round trips), permission checks are baked directly into `UPDATE ... WHERE owner_id = $user_id` and `INSERT ... WHERE EXISTS (SELECT 1 FROM projects WHERE ...)`.

The tradeoff: when a query returns `None`, you can't distinguish "not found" from "forbidden" from a single query. The pattern used here is: attempt the optimistic single query first, only fire a cheap `SELECT 1` existence check on failure. The happy path (99% of traffic) costs 1 round trip; the failure path costs 2.

### Window function pagination — no double queries

`COUNT(*) OVER()` is used on all list endpoints instead of a separate `SELECT COUNT(*)` query. This gives the total count of matching rows alongside each row in a single pass, halving the number of DB round trips for every paginated response.

For `GET /projects`, `DISTINCT` required wrapping in a subquery before applying the window function — because window functions run before `DISTINCT` deduplication, which would produce incorrect counts.

### Soft delete

All three tables (`users`, `projects`, `tasks`) use `deleted_at TIMESTAMPTZ` + `is_active BOOLEAN` instead of hard deletes. Every `SELECT` query filters `WHERE deleted_at IS NULL`. When a project is soft deleted, all its tasks are soft deleted in the same database transaction — so either both succeed or neither does.

This was a deliberate choice over hard deletes for auditability and recoverability.

### Separate read/write connection pools

Two asyncpg pools are initialised at startup:
- **Write pool** → primary DB (INSERT, UPDATE, DELETE)
- **Read pool** → same primary in dev, but the DSN can be pointed at a read replica in production without any code changes

Both pools use `max_inactive_connection_lifetime` to reap idle connections — no connection is held open when not in use. Pools are created on startup and closed gracefully on `SIGTERM`.

### 401 vs 403 — strictly separated

- `401 Unauthorized` — missing or invalid JWT, expired token, user no longer exists
- `403 Forbidden` — authenticated but not allowed to perform this action

One intentional exception: `GET /projects/:id` returns `404` for both "project not found" and "user has no access". Returning `403` would leak the existence of the project to unauthorized users — `404` reveals nothing.


---
## 3. Running Locally

```bash
# 1. Clone and configure
cp .env.example .env

# 2. Run with Docker Compose
docker compose up --build
# Starts Postgres, runs migrations, starts API on http://localhost:8000

# 3. Or run locally
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 3000
```

---
## 4. Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Roll back one step
alembic downgrade -1

# Check current state
alembic current

# Generate a new migration
alembic revision -m "add_column_x_to_tasks"
```

Migrations run automatically when the docker starts. Migrations are written with raw `op.execute()` SQL — no SQLAlchemy ORM helpers — so the SQL is exactly what runs against the database.

---

## 5. Test Credentials
Email:    test@example.com
Password: password123
---
## 4. API Reference

Link to postman collection : https://www.postman.com/science-explorer-30952400/workspace/taskflow/collection/40378732-b6135600-dd2c-4b1b-b062-06e66f7f8807?action=share&creator=40378732

Interactive docs: `http://localhost:3000/docs`


### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register — returns `{ token, user }` |
| POST | `/auth/login` | Login — returns `{ token, user }` |

All other endpoints require: `Authorization: Bearer <token>`

### Projects
| Method | Endpoint | Auth rule |
|---|---|---|
| GET | `/projects?page=1&limit=10` | Owner or assignee |
| POST | `/projects` | Any authenticated user |
| GET | `/projects/:id?page=1&limit=10` | Owner or assignee |
| PATCH | `/projects/:id` | Owner only |
| DELETE | `/projects/:id` | Owner only — soft deletes all tasks too |

### Tasks
| Method | Endpoint | Auth rule |
|---|---|---|
| GET | `/projects/:id/tasks?status=&assignee_id=&page=1&limit=10` | Project member |
| POST | `/projects/:id/tasks` | Any authenticated user |
| PATCH | `/tasks/:id` | Project owner or assignee |
| DELETE | `/tasks/:id` | Project owner or task creator |
| GET | `/projects/:id/stats` | Project member |


---


## 7. What You'd Do With More Time
**Shortcuts taken:**
- **offset based pagination** — I am using offset based pagination, I could have used cursor based pagination as offset pagination still scans the whole table and can cause issues at scale (keyset pagination on `created_at + id` for production use).

**What would be improved:**
- **Fixed response format** - I would have standardize the API responses across the service by introducing a BaseHTTPResponse structure (status, status_code, data, message, detail) and make sure it’s followed consistently across all endpoints so the responses are predictable and easier for the client to work with.
- **Rate limitter on public endpoints** - I would have added ratelimitter(IP based) to register and login endpoints to prevent it from beinging spammed.
- **Caching on list and stats**
- **Project membership model is implicit** — membership is inferred from task assignment, which creates a chicken-and-egg problem (new project has no assignees, so only owner can interact initially). Would add an explicit `project_members` join table with roles (`owner`, `member`) to make access control cleaner and more flexible.
- **Secrets management** — JWT secret and DB credentials are in `.env`. In production these should come from a secrets manager (AWS Secrets Manager, Vault) not environment variables.
