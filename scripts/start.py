"""Container / production entry point.

1. Apply database migrations (alembic upgrade head). Existing data is kept.
2. Optionally seed the fictional demo data (GRANTFINDER_SEED_DEMO_DATA=true);
   seeding only ever writes into an EMPTY database.
3. Start one uvicorn process (single process = simple, safe SQLite writes).

    python -m scripts.start
"""

import os
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import make_engine
from app.demo_data import seed_demo_data
from app.timeutils import today_riga

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def migrate(database_url: str) -> None:
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "head")


def main() -> None:
    settings = get_settings()
    migrate(settings.database_url)

    if os.environ.get("GRANTFINDER_SEED_DEMO_DATA", "").lower() in ("1", "true", "yes"):
        engine = make_engine(settings.database_url)
        with sessionmaker(bind=engine)() as session:
            print(seed_demo_data(session, today_riga()).message, flush=True)
        engine.dispose()

    uvicorn.run(
        "app.main:app",
        host=os.environ.get("GRANTFINDER_BIND_HOST", "127.0.0.1"),
        port=int(os.environ.get("GRANTFINDER_PORT", "8000")),
        workers=1,
        # Trust X-Forwarded-For/Proto only from the configured proxy addresses.
        proxy_headers=True,
        forwarded_allow_ips=os.environ.get("GRANTFINDER_FORWARDED_ALLOW_IPS", "127.0.0.1"),
        server_header=False,
        access_log=True,
    )


if __name__ == "__main__":
    main()
