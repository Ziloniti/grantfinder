# GrantFinder: development status

## Course brief: key facts (Nosleguma_darba_prasibas.pdf, local copy, git-ignored)

- **Submission deadline and defence: 21.12.2026.**
- T1 topic: **approved** (owner confirmation 2026-12-21).
- MCP is required by the written brief: V3 = an MCP address that Claude can add as a custom connector, plus the tool list. O4: at least 3 read-only tools, each description says when to use it, and "not found" is reported. O5: the page and the MCP server are public until grading.
- O2 is checked by adding a record, restarting the server and confirming the record is still there.
- Defence: a 25-minute change task done with an AI agent (new field / sort / validation rule / MCP output field), then a 15-minute demo (Claude question → edit on page → same question → invalid input).

Markers: [done] [pending] [blocked]. A stage's commit hash is filled in during the following stage, because a commit cannot contain its own hash.

## Environment (preflight 2026-12-21)

| Item | Result |
|---|---|
| OS | Windows 11 (10.0.26300), AMD64 |
| Shell | PowerShell 5.1 (Git Bash also available) |
| Python | 3.13.17 and 3.15 present. **3.12.10 installed per-user on 2026-12-21** (winget, official python.org build, no PATH change). Project `.venv` uses 3.12.10 |
| Git | 2.56.1; global identity present (`Ziloniti`, GitHub noreply email) |
| Docker | **not available**. Owner decision 2026-12-21: no local Docker install (would need admin rights, WSL2 and a restart on a work PC); container build, persistence and ARM64 tests will run on Spark 2 at deployment |
| PyPI access | available |
| Port 8000 | occupied by an unrelated local process; use 8010 for local runs |

## Stages

| # | Stage | Status |
|---|---|---|
| 1 | Repository initialisation, config, health endpoint, smoke test | [done] `517cf1e` |
| 2 | Relational schema and Alembic migrations | [done] `ed95964` |
| 3 | Idempotent synthetic demo dataset | [done] `a14de92` |
| 4 | Search and validation services | [done] `ff0c3c5` |
| 5 | Dashboard and opportunity views | [done] `621d82b` |
| 6 | Administrator authentication and validated editing | [done] `60ed663` |
| 7 | Read-only REST API and AI tool contracts (+ MCP adapter) | [done] `ca22e03` |
| 8 | Docker packaging and persistence | [done] `e3eef1d`; container verified on ARM64 at deployment |
| 9 | RTU technical description and user guide | [done] |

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
- **Commit:** `feat: add relational database schema and migrations` `ed95964`.
- **Pending:** Docker/ARM64 checks (no Docker on this workstation).
- **Next:** Stage 3: idempotent synthetic demo dataset (5 programmes, 15–20 opportunities, example.com links) with tests.

### 2026-12-21: Stage 3: idempotent synthetic demo dataset [done]

- **Scope:** fictional dataset (5 programmes, 18 opportunities) relative to a reference date; safe seeding function; CLI script; Europe/Riga business date helper.
- **Files:** `app/demo_data.py`, `app/timeutils.py`, `scripts/__init__.py`, `scripts/seed_demo_data.py`, `tests/test_seed.py`, `requirements.txt` (+tzdata 2026.6), `.gitignore` (local course brief).
- **Design decisions:**
  - **Seed only into an empty database.** If any programme or opportunity exists, nothing is written and a clear message is printed. This makes the seed idempotent, means human edits are never overwritten, and means a real database is never wiped. There is no `--force` or reset option.
  - Deadlines are day offsets from a reference date (default: today in Europe/Riga; `--reference-date` for reproducible demos and tests). The dataset always contains deadlines on day 0, inside 30 days, on exactly day +30, on day +31, in the past, plus rolling and unknown deadlines.
  - All names are invented; every description ends with "Fictional demonstration data, not a real funding call or programme."; all links are `https://example.com/grantfinder-demo/...`.
  - Unknowns are NULL (funding, TRL, relevance) or the `unknown` enum value, never zero.
  - The data is tailored to the T2 demo questions: 5 fixed deadlines in the next 30 days; 5 solo-allowed calls whose TRL range includes 6 (one of them expired, "Aurora Spring Call (previous round)"); nothing about e.g. "space tourism", for the not-found question.
  - `tzdata` was added because Windows and slim Linux images have no IANA time zone database.
- **Commands and results:**
  - `.\.venv\Scripts\python.exe -m pytest -q` → 37 passed (Python 3.12.10).
  - `python -m scripts.seed_demo_data` on `data/grantfinder.db` → "Seeded 5 fictional programmes and 18 fictional opportunities (reference date 2026-12-21)." Second run → "Database already contains data (5 programmes, 18 opportunities). Nothing was changed."
- **Commit:** `feat: add idempotent synthetic demo dataset` `a14de92`.
- **Next:** Stage 4: search/filter/deadline/summary services and validation schemas with user-friendly messages.

### 2026-12-21: Stage 4: search and validation services [done]

Owner authorised Stages 4–8 to run back to back (one tested commit per stage; stop before admin password, GitHub and deployment).

- **Scope:** Pydantic input schemas with user-friendly, field-specific messages; shared search/filter/sort/pagination; upcoming deadlines; dashboard summary; validated create/update of opportunities and programmes; JSON serializers for the API and tools.
- **Files:** `app/schemas/{common,opportunity,programme}.py`, `app/services/{opportunities,programmes,serializers}.py`, `tests/test_services.py`, `tests/test_validation.py`, `tests/conftest.py` (`seeded_session`, `REF_DATE`).
- **Rules implemented (tested):**
  - TRL filter: a record matches only if **both** bounds are known and `trl_min ≤ TRL ≤ trl_max`. Records left out because of an unknown or half-known range are counted (`excluded_unknown_trl`) and explained in `notes`. The same applies to minimum funding with unknown amounts.
  - Upcoming deadlines: fixed deadlines from today to today + N days inclusive (N = 0–365), soonest first. Rolling, unknown and expired deadlines are excluded. "Today" is passed in, so tests are deterministic.
  - Deadline states: `upcoming` (fixed, ≥ today), `expired`, `rolling`, `unknown`; `open` = upcoming or rolling.
  - Default sort "deadline": open fixed deadlines soonest first, then rolling, unknown, and expired (most recent first). Other sorts come from an allowlist; NULLs always sort last.
  - Text search is case-insensitive over title, description, programme name and organisation; LIKE wildcards are escaped.
  - Summary: counts only (open, expired, unknown deadline, upcoming 30 days, active pipeline, high relevance ≥ 8, per status). No funding totals, because amounts with different bases or unknown values cannot be added up meaningfully.
  - Invalid input raises `InputValidationError({field: message})` and nothing is saved. Error messages exist for blank title, http(s) URL (rejects `javascript:` and missing scheme), negative or non-integer funding, rate 0–100, score 1–10, TRL 1–9, TRL min ≤ max, fixed deadline ⇔ date, date format, enum values and an existing programme. Programme names are unique case-insensitively.
- **Commands and results:** `pytest -q` → 101 passed.
- **Commit:** `feat: implement opportunity search and validation services` `ff0c3c5`.

### 2026-12-21: Stage 5: dashboard and opportunity views [done]

- **Scope:** read-only HTML views with Jinja2 and local CSS (no CDN, no JavaScript): dashboard `/`, list `/opportunities` (search, 10 filters, sort, reset, empty state, filter state kept, pagination), detail `/opportunities/{id}`, programmes `/programmes`, friendly 404. Mobile layout turns tables into labelled cards. A fictional-data banner appears on every page.
- **Refactor:** the app factory creates its own engine and session factory (`app.state`); `app/deps.py` provides `get_db` and `get_today`. Tests override `get_today` with 2026-12-21 and point each app at a temporary database.
- **Files:** `app/main.py`, `app/deps.py`, `app/templating.py`, `app/routes/web.py`, `app/templates/**`, `app/static/css/app.css`, `app/database.py`, `tests/test_web.py`, `tests/conftest.py` (`make_client`), `requirements.txt` (+Jinja2).
- **Design notes:** dashboard cards link to the matching filtered list; expired deadlines are struck through with "closed N days ago"; funding is always shown with its basis; unknown values are written out ("Unknown", "Not verified", "Not scored"); source links are rendered only for http(s) URLs with `rel="noopener noreferrer"`; invalid filter values are ignored with a visible message. The pipeline bars use `<progress>` (no inline styles, compatible with a strict CSP).
- **Commands and results:** `pytest -q` → 115 passed. Live check with uvicorn on port 8010 against the seeded `data/grantfinder.db`: `/`, `/opportunities`, `/opportunities/1`, `/programmes`, `/static/css/app.css`, `/healthz` → 200; `/opportunities/999` → 404; TRL 6 + solo filter → "5 opportunities match" plus the unknown-TRL note.
- **Pending (manual):** visual check in a desktop and a mobile browser (owner). No browser automation is available in this environment.
- **Commit:** `feat: build responsive GrantFinder dashboard and opportunity views` `621d82b`.

### 2026-12-21: Stage 6: administrator authentication and validated editing [done]

- **Scope:** single administrator login (Argon2id hash from the environment), signed session cookie, CSRF tokens, login throttling, authenticated create/edit for opportunities and programmes, security headers, request size limit, production fail-safe configuration, and a password-hash helper script.
- **Files:** `app/auth.py`, `app/config.py`, `app/main.py`, `app/routes/admin.py`, `app/templating.py`, `app/templates/{base,login,_form_macros}.html`, `app/templates/{opportunities,programmes}/form.html`, list/detail templates (admin-only controls), `app/schemas/opportunity.py` (cross-field fix), `scripts/hash_password.py`, `tests/test_auth.py`, `tests/test_validation.py`, `tests/test_health.py`, `.env.example`, `requirements.txt` (+python-multipart, itsdangerous, argon2-cffi).
- **Security design:**
  - Each write route uses `require_admin` (server-side) and checks the CSRF token. Anonymous GET of a form redirects to login; anonymous POST → 403, nothing saved. Read routes never change data.
  - Session cookie `grantfinder_session`: signed (itsdangerous), HttpOnly, SameSite=Lax, Secure in production, 8 h lifetime. The session is regenerated on login. Logout is a POST with CSRF.
  - Login: constant-time username comparison and a dummy hash verification (no username enumeration via timing). After 5 failures within 15 minutes, login is locked for that client (in-memory, single process). Behind a tunnel all clients share one address, so the lockout is effectively global; this is a documented limitation that slows brute force.
  - `next=` redirect targets are restricted to local paths (open-redirect protection).
  - Production refuses to start without an Argon2 hash and a ≥ 32-character non-placeholder session secret (`ConfigurationError`). Development without a hash: login disabled; without a secret: a random per-process secret.
  - Headers: CSP `script-src 'none'; style-src 'self'; frame-ancestors 'none'`, nosniff, X-Frame-Options DENY, Referrer-Policy, HSTS in production. Request bodies over 1 MB → 413 (except `/mcp`, which has its own 4 MiB limit).
  - Password hash creation: `python -m scripts.hash_password` (getpass, no shell history). The printed `.env` line uses single quotes; verified that pydantic-settings/python-dotenv read the `$` characters literally. **Docker Compose `env_file` reading of the same line is pending verification on Spark 2.**
- **Forms:** field-specific messages next to each input (`aria-invalid`, `aria-describedby`), a summary of errors at the top, entered values preserved, nothing saved on error (400). Flash message after a successful save.
- **Bug found and fixed:** cross-field rules (TRL order, deadline/date) ran only after all single-field rules passed, so users had to submit twice to see every error. Found by `test_invalid_form_shows_field_errors_and_keeps_values`. Regression tests were added in `test_validation.py` (`uzvednes.md` mistake #5).
- **Commands and results:** `pytest -q` → 155 passed.
- **Commit:** `feat: add administrator authentication and validated editing` `60ed663`. (The RTU checklist update for Stage 6 failed in the doc script and was committed with Stage 7.)

### 2026-12-21: Stage 7: read-only REST API and MCP tools [done]

- **Scope:** REST API `/api/v1/*` (programmes, opportunities search, detail, deadlines, summary); transport-independent tool functions (`app/tools.py`); MCP adapter (`integrations/mcp_server.py`) served by the main app at `/mcp`; MCP smoke-test script.
- **Library check:** installed `mcp` 2.4.0. In 2.x, `FastMCP` is renamed `MCPServer` (`mcp.server.mcpserver`); `mcp.server.fastmcp` raises an explanatory ModuleNotFoundError. API verified by reading the installed source: `streamable_http_app(streamable_http_path, stateless_http, json_response, transport_security)`; the session manager must run in the host app's lifespan, and `.run()` works once per instance.
- **Design decisions:**
  - MCP is served **inside the main app process** (one process and one SQLite writer; the same session factory and services). It is added as the exact route `/mcp` (no `/mcp/` redirect, which could break POST clients). It can be switched off with `GRANTFINDER_MCP_ENABLED=false`; the web app works without it (tested).
  - Transport: Streamable HTTP, stateless, JSON responses (no SSE streams needed for read-only tools; proxy-friendly). GET `/mcp` → 405.
  - DNS-rebinding protection: Host must be in `GRANTFINDER_MCP_ALLOWED_HOSTS` (default `127.0.0.1:*,localhost:*`); Origin, when sent, must be in `GRANTFINDER_MCP_ALLOWED_ORIGINS` (default `https://claude.ai,https://claude.com`). **The public hostname must be added at deployment; which Origin header the Claude connector sends is to be verified at deployment.**
  - 4 tools (the brief requires ≥ 3): `search_opportunities`, `get_opportunity_details`, `get_upcoming_deadlines`, `list_programmes`. Each description begins "Use this …" (when to use it); each is annotated `readOnlyHint=true, destructiveHint=false`. Each result includes `reference_date` and a data notice (fictional demo data; a match is not eligibility). Not-found and empty results are explicit (`found: false`, `message`). Invalid arguments → MCP tool error.
  - The MCP tools use the same "today" dependency as the web and API (test override honoured).
  - REST API: query parameters validated by the same `OpportunitySearch` model (unknown parameters → 422; page_size ≤ 100; days 0–365). There are no write methods (POST/PUT/DELETE → 405).
- **Commands and results:**
  - `pytest -q` → 182 passed (incl. `test_site_api_and_tool_agree_before_and_after_web_edit`: dashboard, `/api/v1/deadlines` and the MCP tool over HTTP agree before and after editing a deadline through the authenticated web form).
  - Live end-to-end: uvicorn on 127.0.0.1:8010 with the seeded dev DB, `python -m scripts.mcp_smoke http://127.0.0.1:8010/mcp` (official MCP client over HTTP) → tools listed, 5 deadlines in 30 days, TRL 6 + solo: 5 (3 excluded as unknown), details found, ID 999999 → found=false, **OK**.
- **Pending:** connecting from Claude as a custom connector (needs the public HTTPS URL) and the 5 T2 screenshots.
- **Commit:** `feat: expose read-only REST API and MCP tools` `ca22e03`.

### 2026-12-21: Stage 8: packaging for persistent deployment [done; container checks pending]

- **Scope:** `Dockerfile` (python:3.12-slim multi-arch, non-root uid 10001, healthcheck, only `/app/data` writable), `docker-compose.yml` (127.0.0.1 port binding, named volume `grantfinder-data`, read-only root FS, `no-new-privileges`, all capabilities dropped, `env_file: .env`), `.dockerignore` (no `.env`, data, Git, tests, docs or master prompt in the image), `scripts/start.py` (migrate → optional seed into an empty DB → one uvicorn process with trusted proxy headers), `scripts/backup_db.py` (sqlite3 online backup + integrity check), `docs/DEPLOYMENT.md` (Spark 2 steps, Cloudflare Tunnel, verification, backup/restore, update; no internal host details).
- **Bug found and fixed (before deployment):** the stylesheet link used `url_for()`, which builds an absolute URL from the scheme the app sees. Behind the HTTPS tunnel that would be `http://…`, so browsers would block the CSS as mixed content. It is now a relative `/static/css/app.css`; regression test `test_stylesheet_link_is_relative`. Proxy headers (`X-Forwarded-Proto/For`) are also trusted from the loopback-only published port, so the login throttle sees real client addresses.
- **Commands and results:**
  - `pytest -q` → 188 passed.
  - Production-mode restart check with real processes (`scripts/start.py`, temporary database, port 8012, generated test credentials, not stored): run 1 migrated and seeded 18 records; signed in through the form; created record 19; invalid submit → 400 with "This field cannot be empty." and "Relevance score must be between 1 and 10."; stopped. Run 2: "Database already contains data (5 programmes, 19 opportunities). Nothing was changed."; record 19 still shown; `mcp_smoke` OK; cookie flags `httponly; samesite=lax; secure`; HSTS and CSP present; `/docs` → 404.
- **Pending (needs Docker on Spark 2):** `docker compose build` on arm64, `healthy` status, volume persistence across `down`/`up`, Compose reading the single-quoted hash, backup/restore test, ARM64 wheels for all dependencies (all are pure Python or publish manylinux aarch64 wheels, but not yet verified by an actual build).
- **Commit:** `build: package application for persistent multi-architecture deployment` `e3eef1d`.

### 2026-12-21: GitHub publication [done]

- Owner created the public repository <https://github.com/Ziloniti/grantfinder> (to be made private after the defence) and gave the URL. Before pushing: all tracked files and the full history were scanned (no internal IPs, host or user names, personal email, keys, hashes, `.env`, databases or master prompt). Literal test-only passwords in tests were replaced with random per-run values (`test: generate random test credentials instead of literal strings`, `b280d87`).
- `git remote add origin https://github.com/Ziloniti/grantfinder.git`; `git push -u origin main` → new branch main.

### 2026-12-21: Stage 9: RTU documentation [done]

- **Files:** `docs/TEHNISKAIS_APRAKSTS.md` (architecture and ER diagrams, tables and rules, MCP tools and flow, why tools are read-only, API, security, run, deploy, tests, limitations, "how to add a field safely"), `docs/LIETOTAJA_PAMACIBA.md` (site steps, admin editing, invalid input messages, connecting Claude, troubleshooting), `docs/DARBA_LAPA_T1_T3.md` (T1 filled; T2 questions and expected answers from the seeded data; T3 links), `docs/PREZENTACIJA.md` (9-slide fact outline), `docs/ekranuznemumi/README.md` (what the 5 real screenshots must show; none taken yet).
- T2 expected answers are checked against the service tests (`test_upcoming_deadlines_window_is_inclusive_and_ordered`, `test_demo_question_trl6_solo`, `test_details_tool_found_and_not_found`, `test_site_api_and_tool_agree_before_and_after_web_edit`). They are valid if the server is seeded on 21.12.2026; otherwise read them from the site first.
- **Commands and results:** `pytest -q` → 188 passed. Commit `docs: add Latvian RTU documentation (Stage 9)` (`1c7c921`), pushed.

### 2026-12-21: Server handoff prompt and publication guard [done]

- Owner request: a prompt file for continuing with Claude (chat) directly on the server, and a rule that files with passwords are never uploaded to the public repository or included with the final documents.
- `docs/CLAUDE_DEPLOYMENT_PROMPT.md`: paste-in prompt with project state, hard rules (secrets stay in `.env` on the server, redaction, `private/` for login notes, no `down -v`, no Cloudflare change without explicit yes, honesty), step-by-step deployment with expected outputs, the known risks (Compose `$` in the hash, MCP Host/Origin), T2 screenshots, doc updates, the ZIP via `git archive` and the post-defence private switch. No internal addresses or user names.
- `scripts/check_no_secrets.py`: blocks forbidden files (`.env`, databases, `data/`, backups, `private/`, keys, tunnel credentials, master prompt, course PDF, logs) and secret-looking content (Argon2 hashes, session secret values, private keys, tunnel and GitHub tokens, private network addresses) in Git-tracked files or a ZIP (`--zip`). `.gitignore` extended (`private/`, `secrets/`, `cloudflared/`, `*credentials*`, `*.secret`).
- **Commands and results:** `python -m scripts.check_no_secrets` → `Checked 83 files: OK`; `pytest -q` → 192 passed (4 new tests).
- **Note:** the master prompt originally said not to install Claude Code on the servers; the handoff prompt is written for Claude chat (owner runs commands and pastes redacted output). Whether to run a local Claude agent on the server is the owner's decision.

### 2026-12-21: Deployment and MCP verification [done]

- **Host:** a DGX Spark (ARM64). The planned second Spark had no working DNS at that moment, so the owner chose the first one; migration is possible later without changing the public URL.
- **Commands and results:**
  - `docker compose build` on `aarch64` → image built; first ARM64 build.
  - `docker compose up -d` → `healthy`; `Running upgrade -> 0001`; `Seeded 5 fictional programmes and 18 fictional opportunities (reference date 2026-12-21)`; `/healthz` → `{"status":"ok"}`; `/api/v1/summary` → total 18.
  - The hash read inside the container starts with `$argon2id$` (Compose does not interpolate the single-quoted value).
  - `scripts.mcp_smoke http://127.0.0.1:8000/mcp` → OK (5 deadlines in 30 days).
  - Persistence: record 19 added through the form; total 19 before, after `docker compose restart`, and after `docker compose down` + `up -d`.
  - `scripts.backup_db` → backup written.
  - Separate Cloudflare Tunnel in its own container: 4 registered connections; the host's existing tunnel service was not changed.
  - Public URL: `/healthz` → ok; `/static/css/app.css` → 200; `scripts.mcp_smoke https://grantfinder.blackprint.uk/mcp` → OK. Owner confirmed the page on a phone.
  - Claude custom connector connected without sign-in; no Host/Origin change was needed.
  - T2 questions: 5 of 5 answers match the site; question 4 changed from 5 to 6 calls after the deadline was edited on the page. See `docs/DARBA_LAPA_T1_T3.md` and `docs/ekranuznemumi/`.
  - Presentation (V8): `docs/prezentacija.pptx` and `.pdf`.
- **Not tested:** restore from a backup.

## Remaining (owner actions, in order)

1. Work sheet (V10): `docs/Darba_lapa_Kalnins_Karlis.docx` and `.pdf` are in the repository, because the submission system accepts one file (the ZIP). Review and sign.
2. Final commit and push; ZIP `Kalnins_Karlis_noslegums.zip` from that commit (`git archive`, then `scripts.check_no_secrets --zip`).
3. Send the lecturer the test login personally.
4. After grading: make the repository private; remove the Cloudflare route if the demo is no longer needed.
