# syntax=docker/dockerfile:1
FROM node:22-alpine AS frontend
WORKDIR /web
COPY frontend/ ./
RUN --mount=type=secret,id=proxy_ca \
    if [ -f /run/secrets/proxy_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/proxy_ca; fi; \
    npm ci && npm run build && rm -rf node_modules

FROM python:3.12-slim
WORKDIR /app
ENV PROJECT_ROOT=/app PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DATA_PATH=/app/var/portfolio.ttl
# Keep source installation in one layer, without frontend build dependencies or tests.
RUN --mount=type=bind,target=/source \
    --mount=type=secret,id=proxy_ca \
    set -eu; \
    if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    cp /source/pyproject.toml /source/requirements.lock ./; \
    mkdir backend; cp -R /source/backend/app backend/app; cp -R /source/data data; \
    pip install --no-cache-dir -r requirements.lock; \
    pip install --no-cache-dir --no-deps .; \
    useradd --uid 10001 --create-home portfolio; \
    mkdir var; chown portfolio:portfolio var; chmod -R a+rX /app
COPY --from=frontend --chown=10001:10001 /web/dist frontend/dist
USER portfolio
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
