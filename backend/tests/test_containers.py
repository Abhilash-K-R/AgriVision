"""Tests for Dockerfile security boundaries, compose orchestration, and entrypoints."""

from pathlib import Path
from unittest.mock import patch

from backend.entrypoint import run_migrations


def test_dockerfile_multi_stage_and_security_boundaries() -> None:
    """Verify that backend/Dockerfile enforces multi-stage build and non-root user."""
    dockerfile_path = Path("backend/Dockerfile")
    assert dockerfile_path.exists(), "backend/Dockerfile must exist"

    content = dockerfile_path.read_text(encoding="utf-8")

    # Multi-stage build check
    assert "as builder" in content, "Dockerfile must use a builder stage"
    assert "as runner" in content, "Dockerfile must use a runner stage"

    # Principle of Least Privilege: non-root user creation & usage
    assert "useradd" in content, "Dockerfile must provision a dedicated user"
    assert "USER appuser" in content, "Dockerfile must switch to a non-root user"

    # Orchestration healthcheck probe
    assert "HEALTHCHECK" in content, "Dockerfile must declare a HEALTHCHECK instruction"
    assert "/api/v1/health" in content, "HEALTHCHECK must probe /api/v1/health"

    # Entrypoint configuration
    assert "backend/entrypoint.py" in content, (
        "Dockerfile must launch via backend/entrypoint.py"
    )


def test_dockerignore_exclusions() -> None:
    """Verify that .dockerignore excludes heavy datasets, virtualenvs, and secrets."""
    dockerignore_path = Path(".dockerignore")
    assert dockerignore_path.exists(), ".dockerignore must exist"

    content = dockerignore_path.read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines() if line.strip()]

    # Critical exclusions
    assert ".git" in lines
    assert ".venv" in lines
    assert "ml/data" in lines or "ml/data/" in lines
    assert ".env" in lines
    assert "user/" in lines


def test_docker_compose_healthcheck_dependencies() -> None:
    """Verify that docker-compose.yml enforces healthcheck gating and dependencies."""
    compose_path = Path("docker-compose.yml")
    assert compose_path.exists(), "docker-compose.yml must exist"

    content = compose_path.read_text(encoding="utf-8")

    # Service definitions
    assert "services:" in content
    assert "db:" in content
    assert "backend:" in content
    assert "frontend:" in content

    # Healthcheck gating to prevent startup race conditions
    assert "condition: service_healthy" in content, (
        "backend must depend on db condition: service_healthy"
    )
    assert "pg_isready" in content, "db service must define a pg_isready healthcheck"
    assert "/api/v1/health" in content, (
        "backend service must define a /api/v1/health healthcheck"
    )


def test_entrypoint_run_migrations_handler() -> None:
    """Verify that entrypoint executes Alembic migrations when RUN_MIGRATIONS=true."""
    with (
        patch.dict("os.environ", {"RUN_MIGRATIONS": "true"}),
        patch("alembic.command.upgrade") as mock_upgrade,
    ):
        run_migrations()
        assert mock_upgrade.called


def test_entrypoint_skip_migrations_handler() -> None:
    """Verify that entrypoint skips Alembic migrations when RUN_MIGRATIONS=false."""
    with (
        patch.dict("os.environ", {"RUN_MIGRATIONS": "false"}),
        patch("alembic.command.upgrade") as mock_upgrade,
    ):
        run_migrations()
        assert not mock_upgrade.called
