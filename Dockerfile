# Stage 1: build the frontend.
FROM node:26.15.0-bookworm-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Stage 2: the API server, which also serves the built frontend.
FROM python:3.14.11-slim-bookworm AS app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DATABASE_PATH=/data/app.db
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --root-user-action=ignore -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist ./static
VOLUME /data
EXPOSE 8080
CMD ["uvicorn", "--factory", "app.main:create_app", "--host", "0.0.0.0", "--port", "8080"]
