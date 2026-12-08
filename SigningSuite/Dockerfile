# ============================================================
# Signing Suite — QNAP Docker build (ARM64)
# Multi-stage: Node builds the React frontend, Python serves it.
# The container serves PLAIN HTTP on 0.0.0.0:8030.
# TLS is terminated by the QNAP Caddy front proxy (sign.fergusons.club).
# ============================================================

# ---- Stage 1: Build the React frontend (Node 20, ARM64) ----
FROM node:20-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci
COPY frontend/ ./
RUN chmod -R +x node_modules/.bin/ && npm run build

# ---- Stage 2: Python runtime (Python 3.12 slim, ARM64) ----
FROM python:3.12-slim AS runtime

# System deps: ca-certificates + osslsigncode for Authenticode signing on Linux
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    osslsigncode \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

# Copy backend application code
COPY backend/ ./backend/

# Copy the built frontend from Stage 1
COPY --from=frontend /app/frontend/dist ./frontend/dist/

# Storage mount point for SQLite DB, certificates, logs
VOLUME /app/storage
ENV SIGNINGSUITE_DATA_DIR=/app/storage
ENV SIGNINGSUITE_HTTPS=1
ENV SIGNINGSUITE_AUTO_RESTART=0

# Serve plain HTTP; Caddy on the QNAP terminates TLS.
EXPOSE 8030

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8030"]