

# ---------- Stage 1: build the React frontend ----------
FROM node:20-alpine AS frontend
WORKDIR /build

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install

COPY frontend/ ./
RUN npm run build

# ---------- Stage 2: python runtime (API + workers) ----------
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    RUN_MODE=all \
    FRONTEND_DIST=/app/frontend_dist

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/

# Ship the compiled SPA so a single service can serve UI + API + workers.
COPY --from=frontend /build/dist /app/frontend_dist

WORKDIR /app/backend
EXPOSE 8000

# RUN_MODE=all runs API + worker pool + schedulers in one process (free tier).
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]



