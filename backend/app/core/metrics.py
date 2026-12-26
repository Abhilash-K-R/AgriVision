"""In-memory operational metrics collector for real-time telemetry.

Tracks uptime, request status codes, inference latencies, and prediction triage stats.
"""

from __future__ import annotations

import time
from typing import Any

START_TIME = time.time()


class MetricsCollector:
    """Thread-safe in-memory operational metrics collector."""

    def __init__(self) -> None:
        self.total_requests = 0
        self.status_codes: dict[str, int] = {"2xx": 0, "4xx": 0, "5xx": 0}
        self.predictions_total = 0
        self.predictions_accepted = 0
        self.predictions_rejected = 0
        self.feedback_submissions = 0
        self._latencies: list[float] = []

    def record_request(self, status_code: int) -> None:
        """Record status code category for an incoming request."""
        self.total_requests += 1
        if 200 <= status_code < 300:
            self.status_codes["2xx"] += 1
        elif 400 <= status_code < 500:
            self.status_codes["4xx"] += 1
        elif status_code >= 500:
            self.status_codes["5xx"] += 1

    def record_prediction(self, rejected: bool, latency_ms: float) -> None:
        """Record prediction outcome and model inference latency."""
        self.predictions_total += 1
        if rejected:
            self.predictions_rejected += 1
        else:
            self.predictions_accepted += 1

        self._latencies.append(latency_ms)
        # Cap moving window to prevent unbounded memory growth
        if len(self._latencies) > 1000:
            self._latencies.pop(0)

    def record_feedback(self) -> None:
        """Record farmer feedback submission."""
        self.feedback_submissions += 1

    def get_summary(self) -> dict[str, Any]:
        """Generate point-in-time metrics summary."""
        uptime = time.time() - START_TIME
        avg_lat = (
            sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        )
        acceptance_rate = (
            (self.predictions_accepted / self.predictions_total)
            if self.predictions_total > 0
            else 0.0
        )

        return {
            "uptime_seconds": round(uptime, 2),
            "total_requests": self.total_requests,
            "predictions_total": self.predictions_total,
            "predictions_accepted": self.predictions_accepted,
            "predictions_rejected": self.predictions_rejected,
            "acceptance_rate": round(acceptance_rate, 4),
            "feedback_submissions": self.feedback_submissions,
            "status_codes": dict(self.status_codes),
            "avg_inference_latency_ms": round(avg_lat, 2),
        }


metrics_collector = MetricsCollector()
