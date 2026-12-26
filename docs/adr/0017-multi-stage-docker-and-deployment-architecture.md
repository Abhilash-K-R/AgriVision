# ADR 0017: Multi-Stage Production Docker Packaging, Non-Root Boundaries, and Compose Gating

## Status
Accepted

## Context
Deploying AgriVision to cloud environments (Render, AWS ECS) and maintaining local development parity requires a standardized, secure, and reproducible containerization architecture.

Three critical engineering challenges had to be addressed:
1. **Container Security & Attack Surface:** Naive Dockerfiles run as `root` user and leave build toolchains (GCC, make, development headers) inside the final runtime image. If an application vulnerability is exploited, an attacker gaining shell access has root control and local compilers to execute privilege escalation payloads.
2. **Database Startup Race Conditions:** In container orchestration (`docker-compose.yml`), a standard `depends_on: [db]` only waits for the database container process to spawn; it does not wait for PostgreSQL to finish initializing its storage engine and open port 5432. This causes backend services to crash on startup with connection refused errors.
3. **Build Context Bloat:** Without a comprehensive `.dockerignore`, local machine learning datasets (16,000+ PlantVillage raw images), virtual environments, test suites, and git history get sent to the Docker daemon, resulting in multi-gigabyte build contexts and slow CI builds.

## Decisions

### 1. Multi-Stage Dockerfile (`builder` & `runner`)
We implemented a two-stage build in `backend/Dockerfile` using `python:3.11-slim`:
- **Stage 1 (`builder`):** Installs compilation prerequisites (`build-essential`), creates a virtual environment at `/opt/venv`, and builds wheels for pinned dependencies.
- **Stage 2 (`runner`):** Copies only the compiled virtual environment from `builder`. Build toolchains are completely omitted from the final image, drastically reducing image size and stripping unnecessary binaries.

### 2. Principle of Least Privilege (Non-Root Execution)
We created a dedicated system group and user in the runtime container:
```dockerfile
RUN groupadd -g 10001 appgroup && \
    useradd -u 10001 -g appgroup -s /bin/false -m appuser
USER appuser
```
The application process executes strictly as unprivileged `appuser`, preventing container breakout vulnerabilities from gaining host root access.

### 3. Container Entrypoint & Migration Automation
We created `backend/entrypoint.py` to manage container lifecycle. If `RUN_MIGRATIONS=true` (default), it programmatically invokes `alembic upgrade head` before binding Uvicorn to the dynamically assigned `$PORT` (respecting cloud platform conventions like Render). Using Python instead of a shell script prevents line-ending (CRLF vs LF) syntax errors on Windows workstations.

### 4. Healthcheck Gating in Docker Compose
In `docker-compose.yml`:
- The `db` service defines a healthcheck probe using `pg_isready -U postgres -d agrivision`.
- The `backend` service defines `depends_on: db: condition: service_healthy`.
This ensures that the backend container is only launched once PostgreSQL has completed cluster initialization and is ready to accept database connections.

### 5. Build Context Optimization
We authored a root `.dockerignore` strictly excluding `ml/data/`, `.venv`, `.git`, `node_modules`, `tests`, `docs`, and `.env` secrets from ever entering the Docker build context.

## Consequences

### Positive
- **Lean Container Footprint:** Image size is minimized by omitting compilation toolchains and caching layers.
- **Enterprise Security Compliance:** Zero root execution inside production containers.
- **Zero Startup Race Conditions:** Healthcheck-gated startup eliminates database connection failures on boot.
- **Dynamic Port Compatibility:** Seamlessly runs on Render, Railway, and local Docker Compose.

### Trade-offs & Mitigations
- **Build Duration on First Run:** Building the initial `builder` stage requires compiling wheels, adding ~60 seconds to the first build. This is mitigated by Docker's layer caching, which skips the builder step on subsequent code-only edits.
