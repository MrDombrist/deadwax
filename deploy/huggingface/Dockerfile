# Deadwax on a Hugging Face Space: one container serves the site and the API.
# The Space keeps only this file and its README, the code comes from GitHub

FROM alpine/git:latest AS src
# a new commit on main changes this file, so the clone below is not taken from cache
ADD https://api.github.com/repos/MrDombrist/deadwax/commits/main /tmp/main.json
RUN git clone --depth 1 https://github.com/MrDombrist/deadwax.git /src

# site
FROM node:22-slim AS web
WORKDIR /src/frontend
COPY --from=src /src/frontend/package.json /src/frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY --from=src /src/frontend ./
COPY --from=src /src/backend/app/seed/configurator.json /src/backend/app/seed/configurator.json
RUN npm run build

# api
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    DW_STATIC_DIR=/app/static
WORKDIR /app
COPY --from=src /src/backend/pyproject.toml /src/backend/poetry.lock ./
RUN pip install "poetry>=2,<3" \
    && poetry install --only main --no-root --no-interaction \
    && pip uninstall -y poetry
COPY --from=src /src/backend ./
COPY --from=web /src/frontend/dist ./static

# spaces run the container as uid 1000
RUN useradd -m -u 1000 app && chown -R app /app
USER app
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--forwarded-allow-ips", "*"]
