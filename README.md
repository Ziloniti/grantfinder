# GrantFinder

GrantFinder is a web application for finding and managing funding opportunities (grant calls). The same SQLite database serves:

- people using the web interface (dashboard, searchable list, details, admin editing), and
- an AI assistant using read-only tools (REST API / optional MCP adapter).

> **Status:** Stages 1–9 done (code, tests, packaging, documentation). Deployed on 2026-12-21: <https://grantfinder.blackprint.uk> (MCP: `https://grantfinder.blackprint.uk/mcp`).
>
> Latvian course documentation: [technical description](docs/TEHNISKAIS_APRAKSTS.md), [user guide](docs/LIETOTAJA_PAMACIBA.md), [prompt journal](uzvednes.md), [work sheet T1–T3](docs/DARBA_LAPA_T1_T3.md) ([PDF](docs/Darba_lapa_Kalnins_Karlis.pdf)). See [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md).
>
> All demo data in this project will be **fictional**.

## Requirements

- Python 3.12 (deployment target 3.12.3; local development uses 3.12.10)
- Git
- Docker Compose (deployment; see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md))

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

## Web interface

| Path | Who | What |
|---|---|---|
| `/` | everyone | Dashboard: open calls, deadlines in 30 days, pipeline |
| `/opportunities` | everyone | Search, 10 filters, sorting, pagination |
| `/opportunities/{id}` | everyone | Full record |
| `/programmes` | everyone | Programme list |
| `/login` | admin | Sign in (single administrator) |
| `/opportunities/new`, `/opportunities/{id}/edit` | admin | Validated add/edit forms |
| `/programmes/new`, `/programmes/{id}/edit` | admin | Programme add/edit (no deletion) |

Administrator setup (password is never stored in plain text or shell history):

```powershell
.\.venv\Scripts\python.exe -m scripts.hash_password      # paste the printed line into .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"   # GRANTFINDER_SESSION_SECRET
```

## Read-only REST API

| Endpoint | Description |
|---|---|
| `GET /healthz` | Liveness check |
| `GET /api/v1/programmes` | Programmes with opportunity counts |
| `GET /api/v1/opportunities` | Search: `q`, `programme_id`, `status` (repeatable), `deadline_state` (open/upcoming/expired/rolling/unknown), `deadline_within_days`, `min_funding_eur`, `funding_basis`, `trl`, `consortium_requirement`, `min_relevance`, `sort`, `page`, `page_size` (≤ 100). Unknown parameters → 422 |
| `GET /api/v1/opportunities/{id}` | One record (404 if absent) |
| `GET /api/v1/deadlines?days=30` | Fixed deadlines from today to today + days (0–365) |
| `GET /api/v1/summary` | Dashboard counts |

There are no public write endpoints.

## MCP server (AI tools)

The app serves a read-only MCP endpoint at **`/mcp`** (Streamable HTTP, stateless, JSON responses), built with the official `mcp` Python SDK. Add `https://<host>/mcp` to Claude as a custom connector. The tools call the same service functions and database as the website.

| Tool | Use it when | Returns |
|---|---|---|
| `search_opportunities` | Finding calls by keyword, programme, status, deadline state, TRL, minimum funding, funding basis, consortium rule, relevance | Matching rows with source links, total, and counts/notes for records excluded because a value is unknown; a clear message when nothing matches |
| `get_opportunity_details` | Details of one call by id | Full record, or `found: false` with a message |
| `get_upcoming_deadlines` | "What closes in the next N days?" | Fixed deadlines today…today+N with `days_remaining` and source links |
| `list_programmes` | Which programmes exist | Programmes with ids and counts |

All tools are annotated `readOnlyHint: true`; none can write data or run SQL. Host headers are checked (DNS-rebinding protection): set `GRANTFINDER_MCP_ALLOWED_HOSTS` to include the public hostname.

Check a running endpoint end-to-end with the official client:

```powershell
.\.venv\Scripts\python.exe -m scripts.mcp_smoke http://127.0.0.1:8010/mcp
```

## Docker

```bash
touch .env && chmod 600 .env      # then fill it as described in docs/DEPLOYMENT.md
docker compose up -d --build
curl -s http://127.0.0.1:8000/healthz
```

On start the container applies migrations, optionally seeds demo data into an empty database, and runs one uvicorn process as a non-root user. The SQLite database lives in the named volume `grantfinder-data`, which survives restarts, `docker compose down` and rebuilds. **Never use `docker compose down -v`** (it deletes the volume). Backup: `docker compose exec grantfinder python -m scripts.backup_db`. Full steps, Cloudflare Tunnel and restore are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

Production-like run without Docker (same entry point):

```powershell
$env:GRANTFINDER_PORT = "8010"; .\.venv\Scripts\python.exe -m scripts.start
```

## Publishing safely (no secrets in Git or the ZIP)

Never commit or upload `.env`, password hashes, session secrets, tunnel tokens, databases, backups, logs, or notes containing test logins. Keep such notes in `private/` (git-ignored). Before every push and before handing in the archive, run:

```bash
python -m scripts.check_no_secrets                                   # Git-tracked files
python -m scripts.check_no_secrets --zip ../Kalnins_Karlis_noslegums.zip   # the submission ZIP
```

Both must print `OK`. Build the ZIP with `git archive` from the final commit (see [docs/CLAUDE_DEPLOYMENT_PROMPT.md](docs/CLAUDE_DEPLOYMENT_PROMPT.md)), so untracked files cannot slip in.

## Project layout

```text
app/            FastAPI application (config, database, models; later routes, services, templates)
migrations/     Alembic migration scripts
scripts/        command-line utilities (seeding, password hash, MCP smoke test, secret check)
integrations/   MCP adapter (thin layer over app/tools.py)
tests/          pytest test suite
docs/           development status, RTU documentation (Latvian)
uzvednes.md     prompt journal (Latvian)
```
