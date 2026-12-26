# ADR 0021: Release Candidate Audit, Honest Scope Boundaries, and Environment Contract Sync

## Status
Accepted

## Context
During the final release-readiness pass (Package 10), an engineering audit revealed documentation drift across pre-release artifacts:
1. `README.md` still contained stale Docker Compose startup instructions despite ADR 0018 pausing Docker in favor of native Python/Node execution, and prematurely marked Phase 7–9 deployment and real-world checks as complete.
2. `.env.example` lacked environment variables added in Packages 3–5 (`LOG_FORMAT`, `EXPECTED_MODEL_CHECKSUM`, `DATA_RETENTION_DAYS`, and database pooling variables).
3. `docs/deploy.md` specified `uvicorn main:app` without package qualification (`backend.main:app`) and omitted `alembic -c backend/alembic.ini upgrade head` and `EXPECTED_MODEL_CHECKSUM`.

## Decisions
1. **Honest `v1.0.0-rc1` Labeling:** Label the verified codebase cleanly as **`v1.0.0-rc1`** across `CHANGELOG.md`, `App.tsx`, and `docs/RELEASE_CHECKLIST.md`. Reserve the final `v1.0.0` release tag strictly until live cloud deployment (Neon, Render, Vercel), CI remote runs, and real smartphone outdoor testing are executed.
2. **Synchronize `.env.example` and `docs/deploy.md` with `config.py`:** Add every active environment setting in `backend/app/core/config.py` to `.env.example` and `docs/deploy.md` using the exact module path `backend.main:app`.
3. **Separate Verified Local Gates from Pending Cloud Steps:** Document a two-part release gate in `docs/RELEASE_CHECKLIST.md` so no stakeholder or reviewer mistakes local mock/CI verification for live production validation.

## Consequences

### Positive
- Zero false claims regarding untested live cloud deployments or outdoor field metrics.
- New developers can bootstrap local execution using native Python 3.11+ and Node 24+ directly from `README.md` and `.env.example` without hitting broken module import paths.
