import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Receive, Scope, Send

log = logging.getLogger("deadwax.access")

# api serves only json, so the policy can be very strict
_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
_DOCS_CSP = (
    "default-src 'self'; img-src 'self' data: https://fastapi.tiangolo.com; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; frame-ancestors 'none'"
)


# the site itself: own scripts only, covers from the cover art archive, wasm for the
# meshopt decoder of the 3d models, and the hugging face page may show it in a frame
_SITE_CSP = (
    "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'{hashes}; "
    "style-src 'self' 'unsafe-inline'; font-src 'self' data:; "
    "img-src 'self' data: blob: https://coverartarchive.org https://archive.org "
    "https://*.archive.org https://media.sketchfab.com; "
    "connect-src 'self' data: blob: https://coverartarchive.org https://archive.org "
    "https://*.archive.org; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; "
    "form-action 'self'; frame-ancestors 'self' https://huggingface.co"
)


def site_csp(script_hashes: list[str]) -> str:
    return _SITE_CSP.format(hashes="".join(f" 'sha256-{h}'" for h in script_hashes))


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, hsts: bool, api_prefix: str, site: str | None) -> None:
        super().__init__(app)
        self.hsts = hsts
        self.api_prefix = api_prefix
        self.site = site

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = request_id[:64]
        started = time.perf_counter()

        response = await call_next(request)

        path = request.url.path
        is_docs = path.startswith(("/docs", "/redoc"))
        is_site = self.site is not None and not is_docs and not path.startswith(self.api_prefix)
        h = response.headers
        h["Content-Security-Policy"] = (
            _DOCS_CSP if is_docs else self.site if is_site and self.site else _CSP
        )
        h["X-Content-Type-Options"] = "nosniff"
        if not is_site:
            h["X-Frame-Options"] = "DENY"
        if is_site and path.startswith("/assets/"):
            # file names carry a content hash, they never change
            h["Cache-Control"] = "public, max-age=31536000, immutable"
        h["Referrer-Policy"] = "strict-origin-when-cross-origin"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["X-Request-ID"] = request.state.request_id
        if self.hsts:
            h["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"

        took = (time.perf_counter() - started) * 1000
        log.info("%s %s %s %.1fms", request.method, request.url.path, response.status_code, took)
        return response


class BodySizeLimitMiddleware:
    """Rejects bodies bigger than the limit, also when Content-Length is missing or lies"""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = dict(scope["headers"]).get(b"content-length")
        if declared and declared.isdigit() and int(declared) > self.max_bytes:
            await self._reject(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> dict:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _TooLarge
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _TooLarge:
            await self._reject(scope, receive, send)

    @staticmethod
    async def _reject(scope: Scope, receive: Receive, send: Send) -> None:
        resp = JSONResponse(
            {"error": {"code": "payload_too_large", "message": "Request body is too large"}}, 413
        )
        await resp(scope, receive, send)


class _TooLarge(Exception):
    pass
