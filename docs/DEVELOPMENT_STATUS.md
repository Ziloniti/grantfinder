# GrantFinder: development status

Markers: [done] [pending] [blocked]. A stage's commit hash is filled in during the following stage, because a commit cannot contain its own hash.

## Environment (preflight 2026-12-21)

| Item | Result |
|---|---|
| OS | Windows 11 (10.0.26300), AMD64 |
| Shell | PowerShell 5.1 (Git Bash also available) |
| Python | 3.13.17 and 3.15 present; **3.12 not installed**. Project `.venv` uses 3.13.17 |
| Git | 2.56.1; global identity present (`Ziloniti`, GitHub noreply email) |
| Docker | **not available**; container tests pending |
| PyPI access | available |
| Port 8000 | occupied by an unrelated local process; use 8010 for local runs |

## Stages

| # | Stage | Status |
|---|---|---|
| 1 | Repository initialisation, config, health endpoint, smoke test | [done] |
| 2 | Relational schema and Alembic migrations | [pending] |
| 3 | Idempotent synthetic demo dataset | [pending] |
| 4 | Search and validation services | [pending] |
| 5 | Dashboard and opportunity views | [pending] |
| 6 | Administrator authentication and validated editing | [pending] |
| 7 | Read-only REST API and AI tool contracts (+ MCP adapter) | [pending] |
| 8 | Docker packaging and persistence | [pending] |
| 9 | RTU technical description and user guide | [pending] |

## Log

### 2026-12-21: Stage 1: initialise repository and project configuration [done]

- **Scope:** environment preflight; local Git repository (`main`); FastAPI app factory with `GET /healthz`; environment-based settings (`GRANTFINDER_` prefix); pinned runtime/dev dependencies; project docs skeleton.
- **Files:** `app/__init__.py`, `app/config.py`, `app/main.py`, `tests/test_health.py`, `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `.gitignore`, `.env.example`, `README.md`, `CLAUDE.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/RTU_CHECKLIST.md`, `uzvednes.md`.
- **Commands and results:**
  - `.\.venv\Scripts\python.exe -m pytest -v` → 2 passed (Python 3.13.17). The first run showed a Starlette deprecation warning for `httpx`; after switching to `httpx2`: 2 passed, 0 warnings.
  - Live check: `uvicorn app.main:app --port 8010` → `GET /healthz` returned `{"status":"ok"}`.
- **Commit:** `chore: initialise GrantFinder repository and project configuration` (hash recorded in Stage 2).
- **Blockers / pending:**
  - Python 3.12 compatibility not yet tested locally (deployment target is 3.12.3). It will be covered by the Docker image / Spark tests, or earlier if the owner approves a per-user Python 3.12 install.
  - Docker unavailable on this workstation: container build, ARM64 build and persistence checks are pending.
  - RTU topic approval (T1) pending.
- **Next:** Stage 2: SQLAlchemy models, Alembic migration, SQLite foreign-key enforcement, schema tests.
