# GrantFinder deployment guide (Docker Compose + Cloudflare Tunnel)

Status: **executed on 2026-12-21** on an ARM64 host (build, start, persistence, backup, tunnel, external check, Claude connector). Not tested: restore from a backup. Internal host names, IP addresses and user names are deliberately not written here.

Target: a Linux ARM64 host with Docker and Docker Compose; public URL `https://grantfinder.blackprint.uk` through a dedicated Cloudflare Tunnel.

## 0. Pre-checks on the deployment host

```bash
docker --version && docker compose version
docker ps                                  # note what already runs; nothing here will be touched
ss -ltn | grep -E ':8000\b' || echo "port 8000 free"   # otherwise set GRANTFINDER_HOST_PORT in .env
uname -m                                   # expect aarch64
```

## 1. Get the code

```bash
mkdir -p ~/projects && cd ~/projects
git clone <GitHub repository URL> grantfinder
cd grantfinder
git log --oneline | head
```

## 2. Create the deployment-only `.env` (never committed)

```bash
touch .env && chmod 600 .env
docker compose build                       # builds on this host's architecture (arm64)
# Administrator password hash: typed interactively, not echoed, not stored in shell history
docker compose run --rm -it --no-deps grantfinder python -m scripts.hash_password
# Session secret
docker compose run --rm --no-deps grantfinder python -c "import secrets; print(secrets.token_urlsafe(48))"
nano .env                                  # paste the values (editor, so nothing lands in shell history)
```

`.env` contents (replace the placeholders; keep the single quotes around the hash):

```ini
GRANTFINDER_ADMIN_USERNAME=admin
GRANTFINDER_ADMIN_PASSWORD_HASH='<printed $argon2id$... value>'
GRANTFINDER_SESSION_SECRET=<generated value>
GRANTFINDER_MCP_ALLOWED_HOSTS=grantfinder.blackprint.uk,127.0.0.1:*,localhost:*
GRANTFINDER_SEED_DEMO_DATA=true
GRANTFINDER_HOST_PORT=8000
```

In production the app **refuses to start** if the hash or session secret is missing, short, or a placeholder. Give the test login to the lecturer personally, never in the repository.

**To verify at first start:** that Docker Compose reads the single-quoted hash literally (the `$` characters must not be interpolated). If login fails with a correct password, check `docker compose exec grantfinder python -c "import os; print(os.environ['GRANTFINDER_ADMIN_PASSWORD_HASH'][:10])"`; it must print `$argon2id$`.

## 3. Start and verify locally on the host

```bash
docker compose up -d
docker compose ps                          # STATUS should become "healthy"
docker compose logs --tail=50 grantfinder  # migration + "Seeded 5 fictional programmes ..." on first start
curl -s http://127.0.0.1:8000/healthz      # {"status":"ok"}
curl -s http://127.0.0.1:8000/api/v1/summary
docker compose exec grantfinder python -m scripts.mcp_smoke http://127.0.0.1:8000/mcp   # ends with OK
```

What the container does on every start (`scripts/start.py`): `alembic upgrade head` (keeps existing data) → optional demo seed (only if the database is empty) → one uvicorn process on port 8000 as non-root user `grantfinder` (uid 10001) with a read-only root filesystem; only the volume `/app/data` is writable.

## 4. Persistence check (requirement O2)

```bash
# add a record in the browser (signed in), then:
docker compose restart
docker compose down && docker compose up -d   # container recreated; the volume stays
curl -s http://127.0.0.1:8000/api/v1/summary   # total includes the new record
```

> **Never run `docker compose down -v`** (or `docker volume rm grantfinder-data`) on a live deployment: `-v` deletes the database volume.

## 5. Cloudflare Tunnel (owner action, only after explicit authorisation)

The app listens on **127.0.0.1:8000 of the host only**. Nothing else needs to be exposed.

- If `cloudflared` runs on the host, add an ingress rule to the dedicated tunnel (above the catch-all rule):

  ```yaml
  ingress:
    - hostname: grantfinder.blackprint.uk
      service: http://127.0.0.1:8000
    - service: http_status:404
  ```

  and route DNS: `cloudflared tunnel route dns <tunnel-name> grantfinder.blackprint.uk`.
- If `cloudflared` runs in a container on a Docker network, attach the `grantfinder` service to that network and use `service: http://grantfinder:8000` instead.
- Variant used on 2026-12-21: a dashboard-managed tunnel in its own container, separate from any other tunnel on the host. The token is kept outside the repository in a `chmod 600` file:

  ```bash
  docker run -d --name grantfinder-tunnel --restart unless-stopped --network host \
    --env-file ~/grantfinder-tunnel/token.env --read-only --cap-drop ALL \
    --security-opt no-new-privileges cloudflare/cloudflared:latest \
    tunnel --no-autoupdate --metrics 127.0.0.1:20251 run
  ```

  In the dashboard: the tunnel → Routes → Add route → Published application → `grantfinder.blackprint.uk` → `http://127.0.0.1:8000` (the DNS record is created automatically).
- Do not expose SSH, the Docker socket, or any other service through this hostname. Never print or commit the tunnel token.

## 6. External verification

From another network (phone on mobile data):

- `https://grantfinder.blackprint.uk/` loads with styles (CSS is served from the same origin).
- `https://grantfinder.blackprint.uk/healthz` → `{"status":"ok"}`.
- From the development PC: `.\.venv\Scripts\python.exe -m scripts.mcp_smoke https://grantfinder.blackprint.uk/mcp` → `OK`.

Then connect Claude: **Plugins → Add → Add custom connector** (no sign-in), URL `https://grantfinder.blackprint.uk/mcp`. If the connection fails, check `docker compose logs grantfinder` for a rejected Host or Origin header and add the logged value to `GRANTFINDER_MCP_ALLOWED_HOSTS` / `GRANTFINDER_MCP_ALLOWED_ORIGINS` in `.env`, then `docker compose up -d`.

## 7. Backup and restore

Backup (consistent online copy, safe while running):

```bash
docker compose exec grantfinder python -m scripts.backup_db
docker compose exec grantfinder ls -l /app/data/backups
mkdir -p ~/grantfinder-backups
docker compose cp grantfinder:/app/data/backups/<file>.db ~/grantfinder-backups/
```

Restore (**procedure prepared, not yet tested**):

```bash
docker compose stop grantfinder
docker run --rm --user 10001:10001 -v grantfinder-data:/data -v ~/grantfinder-backups:/b:ro \
  python:3.12-slim cp /b/<file>.db /data/grantfinder.db
docker compose start grantfinder
curl -s http://127.0.0.1:8000/api/v1/summary
```

Backups contain all data and must never be committed or put into the submission ZIP.

## 8. Updating

```bash
docker compose exec grantfinder python -m scripts.backup_db   # back up first
git pull
docker compose up -d --build                                  # migrations run automatically on start
docker compose ps && curl -s http://127.0.0.1:8000/healthz
```
