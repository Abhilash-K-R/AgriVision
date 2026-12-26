# ADR 0018: Pausing Docker Packaging in Favor of Native Python and Node Runtimes

## Status
Accepted

## Context
In Package 7, multi-stage Docker configuration and Docker Compose orchestration files were authored. However, the engineer requested pausing Docker and removing it from the project and resume to prioritize mastering core full-stack software engineering concepts (FastAPI, React, Pydantic, SQLAlchemy, Alembic, and ML inference) before tackling containerization. Furthermore, Docker is not installed on the local developer environment, making local container execution unnecessary for the application's runtime.

## Decision
1. Remove all Docker-specific files: `backend/Dockerfile`, `docker-compose.yml`, `.dockerignore`, `backend/entrypoint.py`, and `backend/tests/test_containers.py`.
2. Standardize local execution purely on native runtimes:
   - Python 3.14 virtual environment (`.venv`) for the FastAPI backend and ONNX Runtime inference.
   - Node.js runtime for the React Vite frontend.
3. Standardize cloud deployment on native managed platforms:
   - Render Native Python Web Service (executing `uvicorn backend.main:app` and `alembic -c backend/alembic.ini upgrade head`).
   - Vercel Edge Network for the frontend single-page application.
4. Remove Docker from resume bullet points so the engineer can speak with 100% confidence on technologies they have thoroughly mastered.

## Consequences

### Positive
- **Simpler Mental Model:** Eliminates container networking, volume mounting, and Docker daemon overhead.
- **Interview Confidence:** The engineer's resume strictly lists technologies they understand and can comfortably explain.
- **Faster Local Development:** Direct native execution with instant Hot Module Replacement (HMR) and sub-second backend reload.

### Trade-offs
- Parity between developer machines and cloud hosting relies on strict dependency pinning (`backend/requirements.txt` and `frontend/package-lock.json`) rather than immutable container images.
