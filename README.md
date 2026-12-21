# GrantFinder

GrantFinder is a web application for finding and managing funding opportunities (grant calls). The same SQLite database serves:

- people using the web interface (dashboard, searchable list, details, admin editing), and
- an AI assistant using read-only tools (REST API / optional MCP adapter).

> **Status:** early development (Stage 3: fictional demo dataset). See [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md).
>
> All demo data in this project will be **fictional**.

## Requirements

- Python 3.12 (deployment target 3.12.3; local development uses 3.12.10)
- Git
- Docker Compose (optional, added in a later stage)

## Local setup

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env       # optional for now
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m alembic upgrade head   # creates/updates data/grantfinder.db
.\.venv\Scripts\python.exe -m scripts.seed_demo_data # fictional demo data, only into an empty DB
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Linux (Bash)

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env              # optional for now
.venv/bin/python -m pytest
.venv/bin/python -m alembic upgrade head          # creates/updates data/grantfinder.db
.venv/bin/python -m scripts.seed_demo_data        # fictional demo data, only into an empty DB
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If port 8000 is already in use, choose another (e.g. `--port 8010`).

Check the server: open <http://127.0.0.1:8000/healthz>. It should return `{"status":"ok"}`.

## Configuration

Settings are read from environment variables with the prefix `GRANTFINDER_`, or from a local `.env` file (never committed). See [.env.example](.env.example).

| Variable | Values | Default |
|---|---|---|
| `GRANTFINDER_ENVIRONMENT` | `development`, `test`, `production` | `development` |
| `GRANTFINDER_DATABASE_URL` | SQLAlchemy URL | `sqlite:///./data/grantfinder.db` |

In `production`, interactive API docs (`/docs`, `/openapi.json`) are disabled.

## Database

SQLite through SQLAlchemy 2, with schema changes managed by Alembic migrations in `migrations/`. Two related tables:

- `programmes`: funding programmes (unique name, organisation, website).
- `opportunities`: individual calls; each belongs to one programme (foreign key, deletion of a referenced programme is refused).

Foreign keys are enforced on every SQLite connection. Domain rules (score 1–10, TRL 1–9, funding ≥ 0, fixed deadline requires a date, …) are also enforced by CHECK constraints in the database. The database file lives in `data/` and is never committed.

## Demo data

`scripts.seed_demo_data` inserts 5 **fictional** programmes and 18 **fictional** opportunities (all links point to example.com). Deadlines are relative to a reference date (default: today, Europe/Riga; override with `--reference-date YYYY-MM-DD`).

The script only writes into an **empty** database. If any data exists, it changes nothing, so it is safe to run repeatedly and never overwrites edits. It has no reset option; to start over in development, delete the local `data/grantfinder.db` yourself and migrate again.

## Project layout

```text
app/            FastAPI application (config, database, models; later routes, services, templates)
migrations/     Alembic migration scripts
scripts/        command-line utilities (demo data seeding)
tests/          pytest test suite
docs/           development status, RTU documentation (Latvian)
uzvednes.md     prompt journal (Latvian)
```
