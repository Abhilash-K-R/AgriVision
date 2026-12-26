"""Structured logging configuration with JSON formatting and request ID support.

Provides standard single-line JSON structured logs for cloud ingestion and
RequestIdMiddleware for distributed tracing across services.
"""

from __future__ import annotations

import json
import logging
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

# Context variable for correlating logs to the active HTTP request ID
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


class RequestIdFilter(logging.Filter):
    """Inject active request ID into standard logging records."""

    def filter(self, record: logging.LogRecord) -> bool:
        request_id = request_id_var.get()
        record.request_id = request_id or "N/A"
        return True


class JSONFormatter(logging.Formatter):
    """Format log records into single-line JSON objects for log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        request_id = (
            getattr(record, "request_id", None) or request_id_var.get() or "N/A"
        )
        log_payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id,
        }

        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        # Include custom extra fields passed via extra={...}
        standard_keys = {
            "name",
            "msg",
            "args",
            "levelname",
            "levelno",
            "pathname",
            "filename",
            "module",
            "exc_info",
            "exc_text",
            "stack_info",
            "lineno",
            "funcName",
            "created",
            "msecs",
            "relativeCreated",
            "thread",
            "threadName",
            "processName",
            "process",
            "message",
            "request_id",
        }
        for key, val in record.__dict__.items():
            if key not in standard_keys:
                try:
                    json.dumps(val)
                    log_payload[key] = val
                except (TypeError, OverflowError):
                    log_payload[key] = str(val)

        return json.dumps(log_payload)


def setup_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """Configure structured logging for the application.

    Args:
        log_level: Logging level string (e.g., "INFO", "DEBUG")
        log_format: Logging format ("json" or "text")
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    handler = logging.StreamHandler()
    if log_format.lower() == "json":
        handler.setFormatter(JSONFormatter())
    else:
        formatter = logging.Formatter(
            (
                "%(asctime)s | %(levelname)s | %(name)s | "
                "request_id=%(request_id)s | %(message)s"
            ),
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(formatter)

    handler.addFilter(RequestIdFilter())
    root_logger.handlers = [handler]
    root_logger.addFilter(RequestIdFilter())

    # Quiet verbose third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.WARNING)


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Middleware to generate, extract, and track request IDs.

    Adds X-Request-ID header to responses and binds ID to thread-local ContextVar.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Extract existing or generate fresh UUID4 request ID
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Set context variable for structured logging
        token = request_id_var.set(request_id)
        request.state.request_id = request_id

        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            request_id_var.reset(token)


def get_logger(name: str) -> logging.Logger:
    """Get a logger configured with request correlation."""
    return logging.getLogger(name)
