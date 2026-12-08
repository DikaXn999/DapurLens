import os
import time
from collections import deque
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware

# Soft limit per IP untuk endpoint guest (bukan kontrol keamanan ketat;
# IP dapat dipalsukan/dirotasi, tujuan utamanya mengontrol pemakaian API).
GUEST_RATE_LIMIT_MAX_REQUESTS = int(
    os.getenv("GUEST_RATE_LIMIT_MAX_REQUESTS", "10")
)
GUEST_RATE_LIMIT_WINDOW_SECONDS = int(
    os.getenv("GUEST_RATE_LIMIT_WINDOW_SECONDS", "60")
)
GUEST_RATE_LIMIT_PATHS = {
    "/api/guest/food-detections",
}


class GuestIPRateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware soft rate-limit per IP untuk endpoint guest."""

    def __init__(
        self,
        app,
        max_requests: int = GUEST_RATE_LIMIT_MAX_REQUESTS,
        window_seconds: int = GUEST_RATE_LIMIT_WINDOW_SECONDS,
        target_paths: set[str] | None = None,
    ):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.target_paths = target_paths or GUEST_RATE_LIMIT_PATHS
        self._hits: dict[str, deque[float]] = {}
        self._lock = Lock()

    def _extract_client_ip(self, request: Request) -> str:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            first_ip = forwarded_for.split(",")[0].strip()
            if first_ip:
                return first_ip
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next):
        if self.max_requests <= 0 or request.url.path not in self.target_paths:
            return await call_next(request)

        now = time.monotonic()
        client_ip = self._extract_client_ip(request)
        cutoff = now - self.window_seconds

        with self._lock:
            timestamps = self._hits.setdefault(client_ip, deque())
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= self.max_requests:
                retry_after = max(
                    1, int(self.window_seconds - (now - timestamps[0]))
                )
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": (
                            "Batas permintaan pindai guest (soft limit) "
                            "terlampaui. Silakan coba beberapa saat lagi."
                        )
                    },
                    headers={"Retry-After": str(retry_after)},
                )

            timestamps.append(now)

        return await call_next(request)


async def http_exception_handler(request, exc: StarletteHTTPException):
    """Menangani HTTP error secara terpusat."""

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


async def validation_exception_handler(
    request,
    exc: RequestValidationError,
):
    """Menangani kesalahan validasi request."""

    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(exc.errors())},
    )


def configure_gateway(app: FastAPI) -> None:
    """Mendaftarkan middleware dan error handler aplikasi."""

    app.add_middleware(GuestIPRateLimitMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )

    app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )