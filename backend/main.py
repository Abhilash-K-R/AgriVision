"""FastAPI application entrypoint.

Configures CORS, middleware, and routers.
"""

from contextlib import asynccontextmanager

from backend.app.api.router import router
from backend.app.core.config import settings
from backend.app.core.logging import RequestIdMiddleware, get_logger, setup_logging
from backend.app.core.metrics import metrics_collector
from backend.app.core.rate_limit import limiter
from backend.app.core.security import SecurityHeadersMiddleware
from backend.app.db.database import create_tables
from backend.app.services.inference import initialize_inference_service
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown."""
    # Setup structured JSON logging
    setup_logging(settings.log_level, settings.log_format)

    # Initialize services
    initialize_inference_service()

    # Initialize database tables
    await create_tables()

    yield
    # Shutdown logic if needed


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware tracking request throughput and HTTP status tier counts."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        metrics_collector.record_request(response.status_code)
        return response


app = FastAPI(
    title="AgriVision API",
    description="Tomato disease diagnosis API",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unhandled 500 exceptions, log with request_id, and sanitize response."""
    request_id = getattr(request.state, "request_id", "N/A")
    logger.error(
        f"Unhandled 500 exception on {request.method} {request.url.path}: {exc}",
        exc_info=True,
        extra={"request_id": request_id},
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": (
                "An unexpected server error occurred. "
                "Please retry or contact support with the request ID."
            ),
            "request_id": request_id,
            "error_code": "INTERNAL_SERVER_ERROR",
        },
        headers={"X-Request-ID": request_id},
    )


# Security, Metrics, Compression, and Observability Middleware
app.add_middleware(MetricsMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "X-Request-ID",
        "X-Session-ID",
        "Authorization",
        "Accept",
    ],
    expose_headers=["X-Request-ID"],
)


# Routes
app.include_router(router)


@app.get("/")
async def root():
    """Describe the API and direct operators to its documentation."""
    return {"message": "AgriVision API is running. See /docs for API documentation."}
