# ────────────────────────────────────────────────────────────────
# Stage 1 — builder
# Install all dependencies (including compilers for bcrypt etc.)
# into an isolated virtualenv that we'll copy to the runtime stage.
# ────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# System build deps needed for psycopg2-binary and bcrypt
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create a venv so the runtime stage gets a clean, portable copy
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt


# ────────────────────────────────────────────────────────────────
# Stage 2 — runtime
# Minimal image: only the venv + application code. No pip, no gcc.
# ────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

WORKDIR /app

# Runtime system lib needed by psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Non-root user for security
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

# Copy venv from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application source
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

RUN chown -R appuser:appgroup /app
USER appuser

EXPOSE 3000

# Uvicorn handles SIGTERM gracefully with --timeout-graceful-shutdown.
# --no-access-log: we handle request logging in our own middleware.
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "3000", \
     "--no-access-log", \
     "--timeout-graceful-shutdown", "30"]
