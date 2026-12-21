"""Seed the fictional demo dataset into an EMPTY, migrated GrantFinder database.

Usage:
    python -m scripts.seed_demo_data                       # reference date = today (Europe/Riga)
    python -m scripts.seed_demo_data --reference-date 2026-12-21
    python -m scripts.seed_demo_data --database-url sqlite:///./data/other.db

If the database already holds any data, nothing is changed (exit code 0).
If the schema is missing, run `python -m alembic upgrade head` first (exit code 2).
"""

import argparse
import sys
from datetime import date

from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import make_engine
from app.demo_data import seed_demo_data
from app.timeutils import today_riga


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--reference-date",
        type=date.fromisoformat,
        default=None,
        help="Date (YYYY-MM-DD) that demo deadlines are relative to. Default: today in Europe/Riga.",
    )
    parser.add_argument("--database-url", default=None, help="Default: GRANTFINDER_DATABASE_URL.")
    args = parser.parse_args(argv)

    engine = make_engine(args.database_url or get_settings().database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        if not {"programmes", "opportunities"} <= tables:
            print("Schema not found. Run `python -m alembic upgrade head` first.", file=sys.stderr)
            return 2
        with sessionmaker(bind=engine)() as session:
            result = seed_demo_data(session, args.reference_date or today_riga())
        print(result.message)
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
