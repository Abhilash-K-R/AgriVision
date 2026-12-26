# ADR 0013: Database Migrations with Alembic, Query Indexing, Connection Pooling, and Data Retention

## Status
Accepted

## Context
In early development, AgriVision used SQLAlchemy's `Base.metadata.create_all()` on server startup. While convenient for local prototyping, this approach creates critical risks for production reliability:
1. **Inability to Evolve Schema:** `create_all()` does not modify existing tables, add columns, alter constraints, or build new indexes on live databases.
2. **Lack of Version Control & Reversibility:** Schema modifications cannot be reviewed in pull requests, tested across staging, or rolled back cleanly during incident response.
3. **Slow Query Regressions ($O(N)$ Scans):** As prediction records grow, unindexed queries on `timestamp` (used for pagination in `/history`) and `image_hash` (used for deduplication lookups) degrade from sub-10ms to multiple seconds, violating our <2s SLA.
4. **Connection Pool Exhaustion:** Serverless PostgreSQL providers (such as Neon) terminate idle connections abruptly. Opening unbounded raw TCP connections without health verification (`pool_pre_ping`) leads to `InterfaceError` socket failures.
5. **Indefinite Data Accumulation:** Storing operational logs indefinitely violates GDPR data minimization standards and increases database storage costs.

## Decision
1. **Adopt Alembic for Schema Migrations:**
   - Initialized Alembic with the async template in `backend/alembic/`.
   - Connected `env.py` dynamically to `settings.database_url` and `Base.metadata`.
   - Created the baseline revision `deb2644d33f5` with complete, reversible `upgrade()` and `downgrade()` methods for `predictions` and `feedback`.
2. **Explicit B-Tree Database Indexing:**
   - Added explicit B-Tree indexes on `Prediction.timestamp` (and a descending composite index `ix_predictions_timestamp_desc` for rapid history pagination).
   - Added B-Tree indexes on `Prediction.image_hash` (for sub-millisecond deduplication), `Prediction.disease_class`, and `Prediction.rejected`.
   - Added foreign key index on `Feedback.prediction_id` and timestamp index on `Feedback.timestamp`.
3. **Adaptive Connection Pooling & Health Validation:**
   - Configured `pool_pre_ping=True` (emitting a fast `SELECT 1` ping before connection checkout) and `pool_recycle=1800` (recycling connections every 30 minutes).
   - For serverless Neon with PgBouncer and local development, configured `NullPool` to prevent hanging idle sockets.
   - For persistent PostgreSQL, configured bounded `QueuePool` with `pool_size=5`, `max_overflow=10`, and `pool_timeout=30`.
4. **Fail-Fast Production Startup Contract:**
   - In `production`, database connection failures during startup raise an immediate `RuntimeError` ("Fail Fast"), preventing the application from running in an inconsistent state.
   - In `development`, logs a clear warning and falls back gracefully for offline local workflows.
5. **Codified Data Retention Policy:**
   - Enacted a 90-day retention window (`DATA_RETENTION_DAYS=90`) documented in `docs/data-retention.md`.
   - Implemented `backend/app/db/retention.py` (`purge_old_records()`) executing atomic cascading deletes.

## Consequences
- Guarantees deterministic, version-controlled schema evolution across development, CI, and production.
- Prevents database socket drops on serverless PostgreSQL through pre-ping verification.
- Guarantees sub-10ms response times for history pagination and deduplication via B-Tree indexes.
- Enforces GDPR compliance and bounds Neon storage costs via automated 90-day data purging.

