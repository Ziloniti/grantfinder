"""Create an Argon2id hash for the administrator password.

The password is read with getpass (not echoed, not stored in shell history).
Paste the printed line into the deployment-only .env file (single quotes keep
the '$' characters literal for both python-dotenv and Docker Compose).

    python -m scripts.hash_password
"""

import getpass
import sys

from app.auth import hash_password

MIN_LENGTH = 12


def main() -> int:
    password = getpass.getpass("New administrator password (min 12 characters): ")
    if len(password) < MIN_LENGTH:
        print(f"Password too short (minimum {MIN_LENGTH} characters).", file=sys.stderr)
        return 1
    if getpass.getpass("Repeat password: ") != password:
        print("Passwords do not match.", file=sys.stderr)
        return 1
    print(f"GRANTFINDER_ADMIN_PASSWORD_HASH='{hash_password(password)}'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
