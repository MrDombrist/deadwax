import base64
import hashlib
import logging
import mimetypes
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import NotFound, register_error_handlers
from app.core.middleware import BodySizeLimitMiddleware, SecurityHeadersMiddleware, site_csp
from app.db.bootstrap import ensure_ready
from app.db.session import engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


# slim images have no /etc/mime.types, and the renders are webp
mimetypes.add_type("image/webp", ".webp")


def _site(dist: Path) -> tuple[str, list[str]]:
    """index.html and the sha256 of its inline scripts, so the CSP allows exactly them"""
    index = (dist / "index.html").read_text(encoding="utf-8")
    inline = re.findall(r"<script>(.*?)</script>", index, flags=re.S)
    hashes = [base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() for s in inline]
    return index, hashes


def mount_site(app: FastAPI, dist: Path, index: str, api_prefix: str) -> None:
    root = dist.resolve()
    for folder in ("assets", "models"):
        if (dist / folder).is_dir():
            app.mount(f"/{folder}", StaticFiles(directory=dist / folder), name=folder)

    @app.get("/{path:path}", include_in_schema=False)
    async def site(path: str):
        if path.startswith(api_prefix.strip("/")):
            raise NotFound("No such endpoint")
        file = (dist / path).resolve()
        if path and file.is_file() and file.is_relative_to(root):
            return FileResponse(file)
        # every other path is a page of the single page app
        return HTMLResponse(index)


def create_app() -> FastAPI:
    settings = get_settings()
    dist = Path(settings.static_dir) if settings.static_dir else None
    index, hashes = _site(dist) if dist and (dist / "index.html").is_file() else (None, [])
    app = FastAPI(
        title=settings.project_name,
        version="0.1.0",
        description="Records, turntables, guitars and a 3D custom shop",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.api_prefix}/openapi.json",
    )

    # order matters: the last added runs first
    app.add_middleware(
        SecurityHeadersMiddleware,
        hsts=settings.is_production,
        api_prefix=settings.api_prefix,
        site=site_csp(hashes) if index else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        max_age=600,
    )
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_body_bytes)

    if settings.auto_migrate:

        @app.middleware("http")
        async def database_ready(request: Request, call_next):
            try:
                await ensure_ready()
            except Exception:
                logging.getLogger("deadwax.bootstrap").exception("database is not ready")
                return JSONResponse(
                    {"error": {"code": "starting", "message": "Starting up, try again"}},
                    status_code=503,
                    headers={"Retry-After": "5"},
                )
            return await call_next(request)

    register_error_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    if dist and index:
        mount_site(app, dist, index, settings.api_prefix)
    return app


app = create_app()
