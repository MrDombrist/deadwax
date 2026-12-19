# Deadwax in one container: FastAPI serves the API and the built React site

# site
FROM node:22-slim AS web
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
COPY backend/app/seed/configurator.json /src/backend/app/seed/configurator.json
RUN npm run build

# api
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    DW_STATIC_DIR=/app/static \
    PORT=8000
WORKDIR /app
COPY backend/pyproject.toml backend/poetry.lock ./
RUN pip install "poetry>=2,<3" \
    && poetry install --only main --no-root --no-interaction \
    && pip uninstall -y poetry
COPY backend ./
COPY --from=web /src/frontend/dist ./static

RUN useradd -m -u 1000 app && chown -R app /app
USER app
EXPOSE 8000
# the host gives the port in $PORT
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips '*'"]
