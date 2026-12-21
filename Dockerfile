# GrantFinder: single-process FastAPI app + read-only MCP endpoint, SQLite on a volume.
# Multi-architecture base image (linux/arm64 for DGX Spark, linux/amd64). Build on the target host.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    GRANTFINDER_ENVIRONMENT=production \
    GRANTFINDER_DATABASE_URL=sqlite:////app/data/grantfinder.db \
    GRANTFINDER_BIND_HOST=0.0.0.0 \
    GRANTFINDER_PORT=8000

WORKDIR /app

# Unprivileged runtime user; /app/data is the only writable application directory.
RUN groupadd --system --gid 10001 grantfinder \
 && useradd --system --uid 10001 --gid grantfinder --home-dir /app --shell /usr/sbin/nologin grantfinder \
 && mkdir -p /app/data \
 && chown grantfinder:grantfinder /app/data

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini ./
COPY app ./app
COPY integrations ./integrations
COPY migrations ./migrations
COPY scripts ./scripts

USER grantfinder
EXPOSE 8000
VOLUME ["/app/data"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4).status == 200 else 1)"]

CMD ["python", "-m", "scripts.start"]
