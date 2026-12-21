"""Refuse to publish secrets: scan Git-tracked files (default) or a ZIP archive.

    python -m scripts.check_no_secrets                 # all files tracked by Git
    python -m scripts.check_no_secrets --zip Kalnins_Karlis_noslegums.zip

Exit code 0 = clean, 1 = something must be removed before pushing / submitting.
Run it before every `git push` and before handing in the ZIP.
"""

import argparse
import re
import subprocess
import sys
import zipfile
from pathlib import Path

# Files that must never be published (path patterns, case-insensitive).
FORBIDDEN_PATHS = [
    r"(^|/)\.env$", r"(^|/)\.env\.(?!example$)[^/]+$", r"\.db$", r"\.sqlite3?$", r"\.db-(wal|shm|journal)$",
    r"(^|/)data/", r"(^|/)backups?/", r"(^|/)private/", r"(^|/)secrets?/", r"\.pem$", r"\.key$",
    r"(^|/)cloudflared/", r"credentials", r"\.secret$", r"GrantFinder_Claude_Code_Master_Prompt\.md$",
    r"Nosleguma_darba_prasibas\.pdf$", r"\.log$",
]

# Content that looks like a real secret.
FORBIDDEN_CONTENT = {
    "Argon2 password hash": re.compile(r"\$argon2(id|i|d)\$v=\d+\$m=\d+,t=\d+,p=\d+\$[A-Za-z0-9+/]{16,}\$[A-Za-z0-9+/]{16,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "session secret value": re.compile(r"GRANTFINDER_SESSION_SECRET\s*=\s*['\"]?[A-Za-z0-9_\-]{32,}"),
    "password hash value": re.compile(r"GRANTFINDER_ADMIN_PASSWORD_HASH\s*=\s*['\"]?\$argon2\w*\$v=\d+\$m=\d+"),
    "Cloudflare tunnel token": re.compile(r"(TUNNEL_TOKEN|tunnel[_-]?token)\s*[=:]\s*['\"]?eyJ[A-Za-z0-9_\-]{20,}", re.I),
    "GitHub token": re.compile(r"\b(ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}"),
    "internal network address": re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b"),
}

TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".ini", ".yml", ".yaml", ".json", ".html", ".css", ".cfg",
                 ".example", ".mako", "", ".sh", ".ps1", ".env"}


def tracked_files(root: Path) -> list[tuple[str, bytes]]:
    names = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    return [(n, (root / n).read_bytes()) for n in names.decode().split("\0") if n and (root / n).is_file()]


def zip_files(path: Path) -> list[tuple[str, bytes]]:
    with zipfile.ZipFile(path) as z:
        return [(i.filename, z.read(i)) for i in z.infolist() if not i.is_dir()]


def scan(files: list[tuple[str, bytes]]) -> list[str]:
    problems = []
    for name, data in files:
        norm = name.replace("\\", "/")
        if norm.endswith("scripts/check_no_secrets.py"):
            continue  # contains the patterns themselves
        for pattern in FORBIDDEN_PATHS:
            if re.search(pattern, norm, re.I):
                problems.append(f"{name}: file must not be published (matches {pattern})")
                break
        if Path(norm).suffix.lower() in TEXT_SUFFIXES:
            text = data.decode("utf-8", errors="ignore")
            for label, regex in FORBIDDEN_CONTENT.items():
                if regex.search(text):
                    problems.append(f"{name}: contains a {label}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that no secrets would be published.")
    parser.add_argument("--zip", type=Path, help="Scan this ZIP archive instead of Git-tracked files.")
    args = parser.parse_args(argv)
    files = zip_files(args.zip) if args.zip else tracked_files(Path(__file__).resolve().parent.parent)
    problems = scan(files)
    for p in problems:
        print("BLOCKED:", p)
    print(f"Checked {len(files)} files: " + ("OK, nothing secret found." if not problems else f"{len(problems)} problem(s)."))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
