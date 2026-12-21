# GrantFinder: development status

Markers: [done] [pending] [blocked]. A stage's commit hash is filled in during the following stage, because a commit cannot contain its own hash.

## Environment (preflight 2026-12-21)

| Item | Result |
|---|---|
| OS | Windows 11 (10.0.26300), AMD64 |
| Shell | PowerShell 5.1 (Git Bash also available) |
| Python | 3.13.17 and 3.15 present. **3.12.10 installed per-user on 2026-12-21** (winget, official python.org build, no PATH change). Project `.venv` uses 3.12.10 |
| Git | 2.56.1; global identity present (`Ziloniti`, GitHub noreply email) |
| Docker | **not available**; container tests pending |
| PyPI access | available |
| Port 8000 | occupied by an unrelated local process; use 8010 for local runs |

## Stages

| # | Stage | Status |
|---|---|---|
| 1 | Repository initialisation, config, health endpoint, smoke test | [done] `517cf1e` |
| 2 | Relational schema and Alembic migrations | [done] |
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
- **Commit:** `chore: initialise GrantFinder repository and project configuration` `517cf1e`.
- **Blockers / pending:**
  - Python 3.12 compatibility: resolved on 2026-12-21. Python 3.12.10 was installed per-user with the owner's approval, `.venv` was recreated on 3.12.10, and the result was 2 passed.
  - Docker unavailable on this workstation: container build, ARM64 build and persistence checks are pending.
  - RTU topic approval (T1) pending.
- **Next:** Stage 2: SQLAlchemy models, Alembic migration, SQLite foreign-key enforcement, schema tests.

### 2026-12-21: Stage 2: relational schema and migrations [done]

- **Scope:** SQLAlchemy 2.1 models `Programme` (1) → (N) `Opportunity`; enums; engine factory that enables `PRAGMA foreign_keys=ON` on every connection; UTC timestamp type; Alembic (batch mode for SQLite) with the first migration `0001`; schema tests on temporary migrated databases.
- **Files:** `app/database.py`, `app/models/{__init__,enums,programme,opportunity}.py`, `app/config.py` (`database_url`), `alembic.ini`, `migrations/{env.py,README,script.py.mako}`, `migrations/versions/0001_create_programmes_and_opportunities.py`, `tests/conftest.py`, `tests/test_schema.py`, `requirements.txt` (+SQLAlchemy 2.1.10, alembic 1.20.1).
- **Design decisions:**
  - Domain rules are also enforced as DB CHECK constraints (blank title/name, funding ≥ 0, rate 0–100, score 1–10, TRL 1–9, TRL min ≤ max, enum values), as a last line of defence. User-facing validation messages come in Stage 4 (Pydantic/services).
  - Deadline rule: `fixed` ⇔ a date is present. `rolling`/`unknown` must have a NULL date, so they can never be shown as a fixed due date.
  - `funding_max_eur` and `funding_rate_pct` are whole integers (exact; no floats). Fractional percentages are a documented V1 limitation.
  - Programme deletion: `ON DELETE RESTRICT` plus `passive_deletes="all"`; no cascade. The UI will not offer deletion in V1.
  - `programmes.name` is unique (needed for programme selection and an idempotent seed).
  - Enums are stored as readable lowercase VARCHAR with CHECK constraints (not native enums), which keeps migrations portable.
  - Timestamps are stored as naive UTC and returned timezone-aware (`UTCDateTime`); `updated_at` is maintained by the ORM on update.
  - Indexes: `opportunities.programme_id`, `status`, `deadline`, `relevance_score`.
- **Commands and results:**
  - `.\.venv\Scripts\python.exe -m pytest -q` → 27 passed (Python 3.12.10).
  - Manual check that every invalid value is rejected by the *intended* constraint (e.g. `CHECK constraint failed: ck_opportunities_trl_order`, `FOREIGN KEY constraint failed`).
  - `python -m alembic upgrade head` on the default `data/grantfinder.db` → `0001 (head)`; `data/` confirmed git-ignored.
- **Review finding fixed:** the autogenerated migration referenced `app.database.UTCDateTime()` without an import, which would have crashed with a NameError. Replaced it with `sa.DateTime()` and added `render_item` in `env.py` so future migrations never import app code (see `uzvednes.md`, mistake #3).
- **Commit:** `feat: add relational database schema and migrations` (hash recorded in Stage 3).
- **Pending:** Docker/ARM64 checks (no Docker on this workstation).
- **Next:** Stage 3: idempotent synthetic demo dataset (5 programmes, 15–20 opportunities, example.com links) with tests.
