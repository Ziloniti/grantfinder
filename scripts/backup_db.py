"""Consistent online backup of the SQLite database (sqlite3 backup API; safe while the app runs).

    python -m scripts.backup_db                      # -> <db folder>/backups/grantfinder-YYYYmmdd-HHMMSS.db
    python -m scripts.backup_db --output /path/file.db

Restore: stop the app, replace the database file with a backup copy, start the app
(see docs/DEPLOYMENT.md). Backups contain all data: never commit them to Git.
"""

import argparse
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.engine import make_url

from app.config import get_settings


def backup(database_path: Path, output: Path) -> Path:
    if not database_path.exists():
        raise FileNotFoundError(f"Database not found: {database_path}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(f"file:{database_path.as_posix()}?mode=ro", uri=True) as source, \
            sqlite3.connect(output) as target:
        source.backup(target)
    with sqlite3.connect(output) as check:
        result = check.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise RuntimeError(f"Backup integrity check failed: {result}")
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Back up the GrantFinder SQLite database.")
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    url = make_url(args.database_url or get_settings().database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        parser.error("Only file-based SQLite databases are supported.")
    db_path = Path(url.database)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    output = args.output or db_path.parent / "backups" / f"grantfinder-{stamp}.db"
    print(f"Backup written: {backup(db_path, output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
