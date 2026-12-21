# GrantFinder

GrantFinder is a web application for finding and managing funding opportunities (grant calls). The same SQLite database serves:

- people using the web interface (dashboard, searchable list, details, admin editing), and
- an AI assistant using read-only tools (REST API / optional MCP adapter).

> **Status:** early development (Stage 1: project skeleton and health endpoint). See [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md).
>
> All demo data in this project will be **fictional**.

## Requirements

- Python 3.12 or newer (the deployment target uses 3.12; local development has been tested on 3.13)
- Git
- Docker Compose (optional, added in a later stage)

## Local setup

### Windows (PowerShell)

```powershell
py -3.13 -m venv .venv            # or: py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env       # optional for now
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Linux (Bash)

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env              # optional for now
.venv/bin/python -m pytest
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If port 8000 is already in use, choose another (e.g. `--port 8010`).

Check the server: open <http://127.0.0.1:8000/healthz>. It should return `{"status":"ok"}`.

## Configuration

Settings are read from environment variables with the prefix `GRANTFINDER_`, or from a local `.env` file (never committed). See [.env.example](.env.example).

| Variable | Values | Default |
|---|---|---|
| `GRANTFINDER_ENVIRONMENT` | `development`, `test`, `production` | `development` |

In `production`, interactive API docs (`/docs`, `/openapi.json`) are disabled.

## Project layout

```text
app/            FastAPI application (config, routes, services, models, templates)
tests/          pytest test suite
docs/           development status, RTU documentation (Latvian)
uzvednes.md     prompt journal (Latvian)
```
