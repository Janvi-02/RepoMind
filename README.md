# RepoMind — AI GitHub Repository Intelligence & Issue Triage Platform

RepoMind is a full-stack repository intelligence platform built with **FastAPI**, **SQLAlchemy 2.0**, **SQLite WAL + FTS5** (with optional PostgreSQL and Qdrant support), **LangGraph**, **Google Gemini** (with **Ollama** local fallback), and **React 18 + TypeScript + Vite**. It synchronizes GitHub repositories, automatically indexes source code, answers developer questions with verifiable file and line citations, diagnoses issues through a 12-node agentic workflow, performs hunk-grounded Pull Request diff reviews, and generates interactive Mermaid architecture diagrams.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [How the Application Works](#how-the-application-works)
- [Local Installation (Windows)](#local-installation-windows)
- [Environment Variable Setup](#environment-variable-setup)
- [Startup Commands](#startup-commands)
- [Docker Setup & Deployment](#docker-setup--deployment)
- [Testing & Verified Results](#testing--verified-results)
- [API Overview](#api-overview)
- [Screenshots](#screenshots)
- [Known Limitations](#known-limitations)

---

## Project Overview

Understanding unfamiliar codebases, debugging detached stack traces, reviewing pull requests, and onboarding onto large open-source repositories creates high engineering overhead. Generic LLM chat interfaces lack repository context, hallucinate nonexistent files or line numbers, and fail to track repository synchronization state.

RepoMind addresses these gaps with strict grounding and operational reliability:
- **Automatic Repository Sync & Indexing:** Concurrent GitHub REST synchronization for issues, pull requests, commits, and diffs, immediately followed by background source code chunking and indexing.
- **Hybrid Retrieval & Grounded AI:** Combines SQLite FTS5 BM25 ranking with semantic similarity and strict citation verification so answers and diagnoses link to real indexed code lines.
- **Resilient Execution:** Database-backed background job tracking, SQLite WAL concurrency (`busy_timeout=5000`), startup interrupted-job recovery, and explicit stale/partial sync safeguards before AI diff review.

---

## Key Features

- **Concurrent GitHub Ingestion:** Bounded concurrent REST pagination for GitHub `/issues` and `/pulls` with rate-limit handling, deduplication, PR exclusion from issue counts, and selective PR commit/file enrichment.
- **Automatic Source Code Indexing:** Automatically chunks source files upon repository import (`CodeChunker` + `CodeIndexingService`) using bulk hash lookups and batched SQLite/FTS5 writes, supporting incremental re-indexing and manual retry.
- **Hybrid AI Chat Assistant:** Multi-turn persistent conversations (`ConversationService`) supporting four explicit routing modes: `general_ai`, `repo_grounded`, `hybrid_answer`, and `retrieval_only`, with Markdown/GFM rendering and XSS URL sanitization.
- **12-Node LangGraph Issue Solver:** State-driven triage workflow (`solve_issue_graph`) separating `reporter_claims`, `repository_facts`, `ai_hypotheses`, and `unknowns`, enforcing 4-tier snippet verification, Python AST unified diff validation, bounded self-correction, and batch repository triage (`BatchTriageJob`).
- **PR AI Diff Analysis & Sync Consistency:** Reconciles commits and file diffs across force-pushes and rebases, tracks `diff_sync_status` (`complete`, `partial`, `stale`, `failed`), blocks analysis on incomplete diffs (`409 Conflict`), and produces hunk-verified findings (`verified_anchor`).
- **Architecture Intelligence:** Parses repository files into structural graph snapshots (`architecture_snapshots`, `architecture_nodes`, `architecture_edges`), compares snapshot diffs, generates interactive Mermaid diagrams, and supports per-component inspection and Q&A.
- **Authentication & Security Hardening:** Argon2id password hashing (`pwdlib`), JWT bearer auth with database-backed token revocation (`revoked_tokens`) on logout, case-insensitive email lookup, inactive account `403` enforcement, and login/registration rate limiting (`429`).
- **Production Frontend UX:** Lazy-loaded route/component chunks, native accessible `<dialog>` confirmations (`ConfirmDialog`), ARIA live toast feedback (`FeedbackContext`), and interactive PR sync status banners.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API** | Python 3.12+, FastAPI (`>=0.115.0`), Uvicorn, Pydantic v2, HTTPX (`>=0.27.0`) |
| **Agent & AI Orchestration** | LangGraph (`>=0.2.0`), LangChain Core (`>=0.3.0`), `google-genai` (`>=2.0.0`, default `gemini-3.5-flash-lite`), Ollama (`llama3.2` fallback) |
| **Persistence & Retrieval** | SQLAlchemy 2.0, SQLite (`WAL` mode + `FTS5` BM25 + triggers), PostgreSQL driver (`psycopg`), optional Qdrant (`qdrant-client==1.20.0`) + FastEmbed (`fastembed==0.9.1`) |
| **Security** | Argon2id (`pwdlib[argon2]`), `PyJWT`, persistent SQLite token revocation, rate limiting, CORS allowlist |
| **Frontend SPA** | React `18.3.1`, TypeScript `5.6.3`, Vite `5.4.10`, `react-markdown`, `remark-gfm`, `mermaid` (`^12.4.1`), `lucide-react` |
| **Testing** | Backend: `pytest`, `pytest-asyncio`, FastAPI `TestClient`; Frontend: `vitest`, `@testing-library/react`, `jsdom` |
| **Containers & Proxy** | Docker Compose (`backend` Python 3.12-slim with `git`, multi-stage `frontend` Node 22 + Nginx `1.27-alpine`, `qdrant:v1.20.3`) |

---

## System Architecture

```text
RepoMind/
├── backend/
│   ├── app/
│   │   ├── config.py              # Pydantic settings (.env, secret validation)
│   │   ├── database.py            # SQLAlchemy engine, WAL pragmas, FTS5 & schema migrations
│   │   ├── main.py                # FastAPI app, lifespan recovery, /api routers
│   │   ├── security.py            # Argon2id, JWT, persistent token revocation, rate limiting
│   │   ├── agents/issue_solver/   # 12-node LangGraph solver & AST patch validator
│   │   ├── models/                # SQLAlchemy ORM models (users, repos, issues, PRs, jobs, arch, chat)
│   │   ├── routers/               # REST routers (auth, repositories, issues, pulls, analysis, architecture, search, conversations, jobs, system)
│   │   ├── schemas/               # Pydantic DTO contracts
│   │   └── services/              # GitHubClient, IngestionService, CodeIndexingService, RAGService, LLMService, PRAnalysisService, architecture/
│   ├── tests/                     # Backend pytest suite (726+ tests)
│   ├── Dockerfile                 # Python 3.12-slim + curl + git
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api.ts                 # Typed fetch wrapper & token lifecycle
│   │   ├── types.ts               # TypeScript contracts matching backend schemas
│   │   ├── components/            # Dashboard, IssueExplorer, PullRequestDetailModal, ChatExplorer, architecture/, ConfirmDialog, FeedbackContext
│   │   └── __tests__/             # Vitest component & workflow tests
│   ├── Dockerfile                 # Multi-stage build -> Nginx static + /api proxy
│   ├── nginx.conf
│   ├── vitest.config.ts
│   └── package.json
├── docker-compose.yml             # backend + frontend + qdrant + persistent volumes
├── create_tables.py               # Standalone schema initialization helper
├── run_backend.py                 # Uvicorn launcher (reload=False default for background-job safety)
├── start_app.ps1 / start_app.bat  # Windows local dev launchers
└── .env.example                   # Placeholder configuration template
```

### Data & Request Flow

```mermaid
flowchart LR
    UI["React + Vite Frontend (:5173)"] -->|"/api/* (Vite or Nginx proxy)"| API["FastAPI Backend (:8000)"]
    API -->|"REST + Concurrent Pagination"| GH["GitHub API"]
    API -->|"Async Jobs & WAL Persistence"| DB["SQLite (WAL + FTS5) / PostgreSQL"]
    API -->|"Primary Inference"| GEM["Google Gemini"]
    API -->|"Fallback Inference"| OLL["Local Ollama"]
    API -.->|"Optional Vector Sync"| QD["Qdrant (:6333)"]
```

---

## How the Application Works

1. **Authentication:** Users register and log in via `/api/auth/register` and `/api/auth/login`. JWT bearer tokens are validated on protected routes and persisted in `revoked_tokens` upon `/api/auth/logout`.
2. **Repository Import & Sync:** Submitting a repository (`owner/repo` or GitHub URL) queues an `IngestionJob`. `IngestionService` fetches repository metadata, concurrently paginates GitHub `/issues` and `/pulls`, enriches recent PR commits/files, indexes issues/PRs into RAG chunks, and triggers automatic background source code indexing (`CodeIndexingService`).
3. **Codebase Search & Hybrid Chat:** Indexed chunks populate `code_chunks` and `code_chunks_fts`. Users can search symbols (`/api/search`), request grounded code explanations (`/api/search/explain`), or hold multi-turn conversations (`/api/conversations`) that dynamically route general engineering questions vs. repository-grounded queries.
4. **Issue Triage & PR Diff Review:** Engineers can diagnose single issues or batch-triage repositories (`BatchTriageJob`). For Pull Requests, `/api/pulls/{id}/changes` and `/api/pulls/{id}/sync-diffs` reconcile force-pushed/rebased commits and diffs while `/api/pulls/{id}/analyze` executes diff-grounded AI reviews with hunk line verification.
5. **Architecture Intelligence:** Analyzing repository architecture builds structural node/edge snapshots (`ArchitectureSnapshot`), generates interactive Mermaid diagrams, tracks snapshot-to-snapshot diffs, and supports component-level source inspection and AI Q&A.

---

## Local Installation (Windows)

### Prerequisites
- **Python:** 3.12 or higher
- **Node.js:** v18+ (tested with Node v26 / npm 12)
- **Git:** Required for GitHub tree fallback and development
- **Optional:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (for containerized deployment) and [Ollama](https://ollama.com/) (for local LLM fallback)

### 1. Create and Activate Python Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install Backend Dependencies

```powershell
pip install -r backend/requirements.txt
```

### 3. Install Frontend Dependencies

```powershell
cd frontend
npm install
cd ..
```

---

## Environment Variable Setup

Create `.env` from the provided template and populate your own credentials locally (never commit `.env` or `.env.jwt_secret`):

```powershell
Copy-Item .env.example .env
```

Key settings in `.env.example` (all secret fields use placeholders or are blank by default):

| Variable | Default / Example | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | `sqlite:///./repomind.db` | Primary database connection (`sqlite` or `postgresql+psycopg`) |
| `JWT_SECRET_KEY` | `replace-with-a-random-secure-secret-key-32-chars-minimum` | Required strong signing key for JWT sessions (`docker compose` enforces presence) |
| `GITHUB_TOKEN` | *(blank)* | Optional GitHub PAT for higher API rate limits and private repos |
| `LLM_PRIMARY_PROVIDER` | `gemini` | Primary LLM provider (`gemini` or `ollama`) |
| `LLM_FALLBACK_PROVIDER` | `ollama` | Automatic fallback provider when primary is unavailable |
| `GEMINI_API_KEY` | *(blank)* | Google AI Studio API key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Default Gemini model |
| `OLLAMA_BASE_URL` | `http://host.docker.internal:11434` | Ollama endpoint (`http://localhost:11434` for local host use) |
| `QDRANT_ENABLED` | `false` | Optional vector store integration (SQLite FTS5 hybrid search works with `false`) |

---

## Startup Commands

### Backend (FastAPI on port `8000`)

```powershell
.\venv\Scripts\python.exe run_backend.py
```

- Auto-reload is **disabled by default** in `run_backend.py` to prevent Uvicorn `StatReload` from interrupting active background ingestion/indexing jobs on Windows.
- Opt into development reload only when needed: `.\venv\Scripts\python.exe run_backend.py --reload`
- API root: `http://127.0.0.1:8000` | Swagger UI: `http://127.0.0.1:8000/docs`

### Frontend (Vite dev server on port `5173`)

```powershell
cd frontend
npm run dev
```

- Frontend URL: `http://localhost:5173` (proxies `/api` requests to `http://127.0.0.1:8000`).

### Windows One-Click Launchers

```powershell
.\start_app.ps1
```
*(Or `start_app.bat` from Command Prompt.)*

---

## Docker Setup & Deployment

Ensure `.env` has a valid `JWT_SECRET_KEY` (32+ characters recommended) and stop any local services occupying ports `8000` or `5173`.

### Build and Start Containers

```powershell
docker compose config --quiet
docker compose build
docker compose up -d --wait
```

Services started by `docker-compose.yml`:
- **`backend`** (`repomind-backend`): Python `3.12-slim` with `git` installed, persisting SQLite data in named volume `sqlite_data:/app/data` (`http://localhost:8000`).
- **`frontend`** (`repomind-frontend`): Multi-stage Node 22 build served via Nginx `1.27-alpine` on `http://localhost:5173` with `/api/` reverse-proxied to `backend:8000`.
- **`qdrant`** (`repomind-qdrant`): Qdrant `v1.20.3` bound to `127.0.0.1:6333-6334`.

### Stop Containers Safely (Preserving Data Volumes)

```powershell
docker compose down
```

> **Note:** Do not use `docker compose down -v` if you want to preserve persisted SQLite and Qdrant volumes.

---

## Testing & Verified Results

### Backend Test Suite (`pytest`)

```powershell
.\venv\Scripts\python.exe -m pytest backend\tests -q --tb=short
```

- **Latest Verified Result:** **726 passed, 1 skipped, 0 failed** (the skipped test is the optional live Qdrant roundtrip check when Qdrant server is not active during unit tests).

### Frontend Tests, TypeScript & Production Build (`Vitest` + `tsc` + `Vite`)

```powershell
cd frontend
npm test
npm run build
```

- **Frontend Component & Workflow Tests (`npm test`):** **6 test files, 16 passed, 0 failed** (`auth`, `repositories`, `import_and_indexing`, `chat`, `issue_triage`, and `pull_requests` including REM-07 stale/partial diff-sync states and mocked APIs).
- **TypeScript & Production Bundle (`npm run build` / `tsc && vite build`):** Passed with `0` TypeScript errors; main entry JS bundle reduced to `270.79 kB` (`77.06 kB` gzip) with route/component code splitting and dynamic `mermaid` loading.

---

## API Overview

All application routes are mounted under `/api`:

| Domain | Key Endpoints | Description |
| :--- | :--- | :--- |
| **Health & System** | `GET /api/health`, `GET /api/health/readiness`, `GET /api/system/vector-telemetry` | Liveness, DB/Qdrant readiness, vector sync telemetry |
| **Authentication** | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | Account lifecycle, JWT issuance, persistent token revocation |
| **Repositories & Jobs** | `GET/POST/DELETE /api/repositories`, `POST /api/repositories/{id}/sync`, `GET/POST /api/repositories/{id}/indexing-status`, `POST /api/repositories/{id}/index-code`, `GET /api/jobs/{job_id}` | Repository import, sync polling, code indexing control |
| **Issues & Triage** | `GET /api/repositories/{id}/issues`, `GET /api/issues/{id}`, `GET /api/issues/{id}/duplicates`, `GET /api/issues/{id}/draft-reply`, `POST /api/issues/{id}/diagnose`, `POST /api/repositories/{id}/triage-all`, `GET /api/repositories/{id}/triage-status` | Issue browsing, duplicate candidates, LangGraph diagnosis, batch triage |
| **Pull Requests** | `GET /api/repositories/{id}/pulls`, `GET /api/pulls/{id}/changes`, `POST /api/pulls/{id}/sync-diffs`, `GET/POST /api/pulls/{id}/analyze`, `GET /api/pulls/{id}/analysis-status` | Reconciled commits/diffs, sync status telemetry, AI Diff Analysis |
| **Chat & Search** | `GET/POST/PATCH/DELETE /api/conversations`, `POST /api/conversations/{id}/messages`, `GET /api/search`, `GET /api/search/code`, `POST /api/search/explain` | Hybrid AI chat sessions, FTS5/vector search, cited explanations |
| **Architecture** | `GET /api/architecture/status`, `POST /api/architecture/repositories/{id}/analyze`, `GET /api/architecture/repositories/{id}/snapshots`, `GET .../diagrams`, `POST .../components/ask`, `POST .../changes/compare` | AST architecture snapshots, Mermaid diagrams, diff comparison, component Q&A |

---

## Screenshots

> Add repository screenshots here before publishing to GitHub.

- `[Placeholder] Overview Dashboard — Repository Health, Sync Telemetry & Activity Timeline`
- `[Placeholder] Issue Explorer & 12-Node LangGraph Diagnosis View`
- `[Placeholder] Pull Request Side-by-Side Diffs & AI Diff Review`
- `[Placeholder] Hybrid AI Chat Explorer with Verified Code Citations`
- `[Placeholder] Interactive Architecture Intelligence Mermaid Studio`

---

## Known Limitations

1. **Python AST Patch Validation Scope:** `validate_patch_node` performs syntax AST parsing via Python's built-in `ast.parse()`. Non-Python patches validate unified diff structure and hunk line counts rather than full target-language compilation.
2. **Generated Test Execution:** Proposed pytest regression tests from issue diagnosis are saved for review (`was_executed = False`) and are not automatically executed inside an isolated test sandbox.
3. **Optional Vector Search Default:** `QDRANT_ENABLED` defaults to `false`; semantic retrieval runs cleanly out-of-the-box via SQLite FTS5 BM25 + local 128-d/MiniLM scoring unless Qdrant is explicitly enabled.
4. **Mermaid Vendor Sub-Chunks:** `mermaid.core` and diagram layout sub-chunks (`elk`, `cynefin`) exceed 500 kB individually as upstream third-party assets, though they are dynamically loaded only when rendering architecture diagrams.
5. **Frontend Layout & E2E Coverage:** Automated frontend tests run via `Vitest` + `jsdom` with mocked APIs (no permanent Playwright E2E suite in-repo). At `1280x800`, right-hand navbar controls can require scrolling/tight spacing, and stale/partial PR sync states (`diff_sync_status`) were verified via automated mocked tests rather than forcing a live GitHub outage.
