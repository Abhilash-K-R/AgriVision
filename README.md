# AgriVision

> Mobile-first tomato leaf disease diagnostic intelligence for farmers.

**Live App:** https://agri-vision-zeta-ten.vercel.app/  
**API Health Check:** https://agrivision-api-3zv4.onrender.com/api/v1/health *(Render free tier; first wake may take 30–60s)*

AgriVision allows a grower to photograph a tomato leaf and receive screening across **10 tomato foliage conditions** (9 diseases/pests plus healthy foliage), a confidence score, non-tomato/low-confidence rejection (<70%), and practical next-step guidance.

> **Safety & Privacy:** AgriVision is a tomato-only **decision-support** tool, not a replacement for a certified agronomist. Photos are stripped of EXIF/GPS tags, processed only in RAM, and never saved to disk or object storage. See [PRIVACY_POLICY.md](docs/PRIVACY_POLICY.md) and [TERMS_AND_DISCLAIMER.md](docs/TERMS_AND_DISCLAIMER.md).

---

## Architecture

```mermaid
graph TD
    A[Mobile Web / Camera - React Vite PWA] -->|Pre-compressed Image + X-Request-ID| B[FastAPI Backend - Native Python 3.11+]
    B -->|Magic Bytes, 16MP Guard, EXIF Strip| C[ONNX Runtime CPU - MobileNetV2 10-Class]
    C -->|Softmax Probabilities + 0.70 Safety Gate| B
    B -->|Anonymous Metadata & SHA-256 Hash| D[(Neon PostgreSQL - Alembic + 90d Purge)]
    B -->|Sanitized JSON + GZip + Care Advice| A
```

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, browser `<canvas>` image compression, zero-dependency `node --test` unit suite.
- **Backend:** FastAPI (Python 3.11+), Pydantic v2, SlowAPI rate limiting, GZip compression, structured JSON logs with `X-Request-ID`, `/health`, and `/metrics`.
- **Inference Engine:** ONNX Runtime CPU executing MobileNetV2 (10 tomato classes, SHA-256 startup verification, startup pre-warming).
- **Database:** PostgreSQL / Neon Serverless (SQLAlchemy Async + Alembic migrations, B-Tree indexes, 90-day retention purge).
- **CI/CD:** GitHub Actions (`.github/workflows/ci.yml`: Ruff, Mypy, Pytest coverage gate, ESLint, Node native tests, Vite build).
- **Target Hosting:** Vercel (Frontend) + Render Native Python Web Service (Backend).

---

## Supported Tomato Scope (10 Classes)

| Healthy | Bacterial / Oomycete / Pest | Fungal | Viral |
|---|---|---|---|
| `healthy` | `bacterial_spot`, `late_blight`, `spider_mites` | `early_blight`, `leaf_mold`, `septoria_leaf_spot`, `target_spot` | `mosaic_virus`, `yellow_leaf_curl_virus` |

---

## Repository Structure

```
agrivision/
├── AGENTS.md                  # Mentoring workflow, engineering rules, safety gates
├── README.md                  # Project overview and quickstart
├── CHANGELOG.md               # Versioned changelog tracking packages and releases
├── .env.example               # Full environment variable contract
├── .pre-commit-config.yaml    # Local commit hooks (Ruff, hygiene checks)
├── docs/
│   ├── PROJECT_PLAN.md        # Phase roadmap & Definitions of Done
│   ├── PROGRESS.md            # Completed packages and verification results
│   ├── RELEASE_CHECKLIST.md   # Local audit vs. live cloud & field launch steps
│   ├── LEARNING_LOG.md        # Engineering concepts & sample interview answers
│   ├── PRIVACY_POLICY.md      # Plain-English privacy & ephemeral image policy
│   ├── TERMS_AND_DISCLAIMER.md# Agricultural scope & advisory disclaimer
│   ├── LIMITATIONS.md         # Full-stack failure modes, domain gap & v2 boundaries
│   ├── data-retention.md      # 90-day database purge contract
│   ├── model-card.md          # Benchmarks, threshold tuning & domain gap disclosure
│   ├── deploy.md              # Native Python (Render) & Vercel deployment guide
│   ├── runbook.md             # Production operations & incident response playbook
│   └── adr/                   # Architecture Decision Records (0001-0021)
├── ml/                        # Data prep, PyTorch training, ONNX export & evaluation
├── backend/                   # FastAPI service, Alembic migrations & Pytest suite
└── frontend/                  # React (Vite) PWA client & native Node unit tests
```

---

## Local Quickstart (Native Python + Node)

### Prerequisites
- Python 3.12+ (tested locally on Python 3.14.5)
- Node.js 24+ & npm (required for native `node --test` TypeScript tests)
- Git

### 1. Clone and Configure Environment
```bash
git clone https://github.com/Abhilash-K-R/AgriVision.git
cd AgriVision
cp .env.example .env
```

### 2. Backend Setup & Run (from repository root)
```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r backend/requirements.txt

# Optional if PostgreSQL / Neon is configured in .env:
alembic -c backend/alembic.ini upgrade head

# Start API server
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup & Run
```bash
cd frontend
npm install
npm run dev
```

* API Docs: `http://localhost:8000/docs`
* Health Probe: `http://localhost:8000/api/v1/health`
* Frontend App: `http://localhost:5173`

---

## Verification Gates (Run from Repository Root / `frontend/`)

```bash
# Backend lint, format, strict type check, and test coverage (60% min)
ruff check backend/
ruff format --check backend/
python -m mypy --config-file backend/pyproject.toml backend/app
python -m pytest backend/tests --cov=backend/app --cov-report=term-missing --cov-fail-under=60

# Frontend unit tests, lint, typecheck, and production build
cd frontend
npm test
npm run lint
npm run typecheck
npm run build
```

---

## Package Status & Honest Readiness

* **Completed & Verified Locally (Packages 1–10):** CI gates, upload security & EXIF/GPS stripping, Alembic migrations & retention policy, calibrated 10-class tomato MobileNetV2 ONNX export (`95.40%` validation accuracy across 500 stratified images, `87.00%` leaf coverage & `100%` out-of-scope distractor rejection at `0.70`), JSON logging & metrics, `<2s` warm latency optimizations (`~55ms` CPU inference + canvas compression), native runbook, edge/concurrency/failover test depth, legal/trust disclosures, and release candidate checklist.
* **Pending Manual Execution Before Public `v1.0.0` Tag:** See [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) for provisioning live Neon PostgreSQL, deploying Render + Vercel services, pushing/tagging GitHub remote, testing on a physical smartphone over cellular data, and recording real field-photo accuracy.
