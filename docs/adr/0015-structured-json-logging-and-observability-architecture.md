# ADR 0015: Structured JSON Logging, Distributed Request Tracing, and Operational Telemetry

## Status
Accepted

## Context
As AgriVision transitions to a multi-tiered cloud architecture (FastAPI on Render, React PWA on Vercel, Neon PostgreSQL), troubleshooting production incidents requires robust observability. Traditional plain-text logs formatted with ad-hoc strings create critical operational liabilities:
1. **Unparseable Log Ingestion:** Cloud log aggregators (e.g. Render, Datadog, CloudWatch, GCP Logging) ingest millions of log lines per minute. Plain-text logs require brittle regex parsing to extract error parameters, leading to high parsing overhead and missed alerts.
2. **Untraceable Request Correlation:** When a client experiences an error, correlating the frontend failure to the corresponding backend database query or ONNX inference call is impossible without a shared correlation ID.
3. **Information Disclosure in 500 Responses:** If an unhandled exception occurs in Python, naive frameworks can dump raw tracebacks, internal file system paths, or database connection strings to the public client, creating security vulnerabilities.
4. **Black-Box Uptime:** Basic health checks that only return `{"status": "ok"}` mask underlying dependency degradation, such as database socket drops or model memory exhaustion.

## Decision
1. **Structured Single-Line JSON Logging:**
   - Implemented `JSONFormatter` in `backend/app/core/logging.py` emitting standardized single-line JSON log events:
     `{"timestamp": "...", "level": "INFO", "logger": "...", "message": "...", "request_id": "..."}`.
   - Configurable via `settings.log_format` (`json` default for production; `text` for local development).
2. **End-to-End Request ID Tracing:**
   - Implemented `RequestIdMiddleware` generating a unique UUID4 or extracting the incoming `X-Request-ID` header.
   - Binds `request_id` to a thread-safe `ContextVar` (`request_id_var`) so all internal logs emitted during that request automatically inherit the request ID via `RequestIdFilter`.
   - Injects `X-Request-ID` into every HTTP response header for client-side error correlation.
3. **Global Sanitized Exception Handler:**
   - Implemented an application-level exception handler in `backend/main.py` catching unhandled `Exception` instances.
   - Logs the full traceback securely internally with `request_id`.
   - Returns a clean, sanitized HTTP 500 JSON payload:
     `{"detail": "An unexpected server error occurred...", "request_id": "...", "error_code": "INTERNAL_SERVER_ERROR"}`.
4. **Comprehensive Health & Operational Telemetry:**
   - Enriched `/api/v1/health` to report service uptime, deployment environment, database probe latency (`SELECT 1`), and ONNX model readiness + checksum.
   - Introduced `/api/v1/metrics` managed by `backend/app/core/metrics.py`, reporting request throughput, status code distributions (2xx, 4xx, 5xx), prediction acceptance/rejection triage stats, and moving-window inference latencies.

## Consequences
- Log ingestion engines can query, filter, and alert on structured fields (`level="ERROR"`, `request_id="..."`) with sub-second response times.
- Eliminates security risks from unhandled exception traceback disclosure.
- Allows farmers and operators to quote `request_id` for immediate log lookup.
- Provides real-time visibility into model throughput and inference latency without external agent overhead.
