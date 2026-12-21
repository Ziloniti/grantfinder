# CLAUDE.md: GrantFinder

## Resume protocol
1. Read this file, `GrantFinder_Claude_Code_Master_Prompt.md` (local only, git-ignored) and `docs/DEVELOPMENT_STATUS.md`.
2. Run `git status` and `git log --oneline`. Continue the next incomplete stage; don't redo working code.
3. One stage per request unless the owner authorises more. Stop at each checkpoint for review.

## Commands (Windows PowerShell)
- Tests: `.\.venv\Scripts\python.exe -m pytest`
- Run: `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010` (port 8000 is occupied on this workstation)

## Rules
- Stack: FastAPI, Jinja2, SQLAlchemy 2 + Alembic, SQLite, Pydantic, pytest. Modular monolith.
- Pin dependencies in `requirements.txt` (runtime) / `requirements-dev.txt` (dev). Install only into `.venv`.
- Never commit secrets, `.env`, databases, backups, logs or the master prompt (it contains internal infra details).
- Demo data is fictional only (example.com links). No employer data.
- No deploy, push, remote repo, Cloudflare or Spark access without explicit owner approval.
- Update `docs/DEVELOPMENT_STATUS.md` and `uzvednes.md` (Latvian) every stage. Log only real AI mistakes.
- UI/code in English; official course docs in Latvian.
