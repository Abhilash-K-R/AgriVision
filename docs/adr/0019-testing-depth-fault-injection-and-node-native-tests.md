# ADR 0019: Testing Depth, Fault-Injection Resilience, and Native Node TypeScript Tests

## Status
Accepted

## Context
Through Packages 1–7, AgriVision reached 34 backend tests covering happy paths and core contracts, while the frontend relied on ESLint, TypeScript compilation, and Vite bundling with zero automated unit tests. Additionally, frontend components (`ResultCard.tsx`, `HistoryList.tsx`, and `types/index.ts`) still held legacy 3-class styles (`healthy`, `early_blight`, `late_blight`) and single-underscore string replacements (`replace("_", " ")`), misformatting multi-word classes such as `yellow_leaf_curl_virus` and `septoria_leaf_spot`.

Two key testing questions required an explicit architecture choice:
1. How should we test production failure modes (database outages, rate-limit floods, concurrency races, corrupt uploads) without breaking test isolation or requiring a live PostgreSQL server in CI?
2. How should we introduce frontend unit tests cleanly without adding heavy dependency bloat or breaking our native-runtime simplicity decision (ADR 0018)?

## Decisions

### 1. Concurrency, Fuzzing, Rate-Limit, and Fault-Injection Suite (`backend/tests/test_testing_depth.py`)
We expanded backend automated testing with isolated integration and boundary tests covering:
- **Zero-byte, truncated/corrupt JPEG, WebP, RGBA/Grayscale normalization, and pixel bomb bounds** (`415`, `400`, `413` responses).
- **Concurrent async `/predict` calls (`asyncio.gather`)** proving ONNX Runtime inference safety and per-request `X-Request-ID` isolation via `ContextVar`.
- **Rate-limit saturation (`429 Too Many Requests`)** paired with `limiter.reset()` fixtures before and after each test to prevent cross-test poisoning.
- **Production vs. Development DB fault injection** verifying HTTP `503` fail-fast on `/predict`, `/feedback`, `/history` and `status="degraded"` on `/health` in `production`, versus graceful offline degradation in `development`.

### 2. Frontend Test Runner Choice: Node 24 Native Test Runner vs. Vitest
- **Option A (Chosen): Node.js 24 built-in `node --test` (`node:test` + `node:assert/strict`)** running TypeScript directly via Node's native type-stripping runtime, paired with refactoring `ResultCard`, `HistoryList`, `types/index.ts`, and `utils/diseaseMetadata.ts` for full 10-class tomato consistency.
- **Option B (Deferred):** Installing `vitest`, `jsdom`, and `@testing-library/react` into `frontend/devDependencies`.

**Rationale:** Option A requires zero third-party packages, adds zero `node_modules` weight or lockfile churn, executes in under 300ms, and enforces erasable-only TypeScript (`api.ts`) cleanly while keeping CI simple (`node-version: "24"`).

## Consequences

### Positive
- Backend coverage increased from 87.85% to >92%, closing uncovered failover and error branches in `router.py` and `security.py`.
- All 10 tomato disease classes now render consistently across TypeScript types, UI badges, probability breakdowns, and history cards.
- Frontend pure logic and API client error contracts now run automatically in `npm test` and GitHub Actions CI.

### Trade-offs & Mitigations
- Node's built-in runner tests pure TypeScript helpers, client utilities, and API error contracts rather than rendering full React JSX DOM trees in a simulated browser. Component correctness continues to be verified via strict `tsc --noEmit`, ESLint, and Vite production bundling.
