"""The publication guard must block secrets and secret files, and pass the real repository."""

import secrets
import zipfile

from app.auth import hash_password
from scripts.check_no_secrets import main, scan


def test_repository_is_clean():
    assert main([]) == 0


def test_blocks_secret_files_and_values():
    files = [
        (".env", b"anything"),
        ("data/grantfinder.db", b""),
        ("private/login-notes.md", b"x"),
        ("docs/notes.md", f"GRANTFINDER_ADMIN_PASSWORD_HASH='{hash_password('x' * 16)}'".encode()),
        ("docs/other.md", f"GRANTFINDER_SESSION_SECRET={secrets.token_urlsafe(48)}".encode()),
        ("docs/net.md", ("server at " + ".".join(["192", "168", "1", "20"])).encode()),
    ]
    problems = scan(files)
    flagged = {p.split(":", 1)[0] for p in problems}
    assert flagged == {name for name, _ in files}


def test_allows_placeholders_and_examples():
    files = [
        (".env.example", b"# GRANTFINDER_ADMIN_PASSWORD_HASH='<paste the printed hash line here>'\n"
                         b"# GRANTFINDER_SESSION_SECRET=<generated value>\n"),
        ("README.md", b"Run python -m scripts.hash_password"),
    ]
    assert scan(files) == []


def test_zip_scan(tmp_path):
    path = tmp_path / "submission.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("grantfinder/README.md", "ok")
        z.writestr("grantfinder/.env", "GRANTFINDER_SESSION_SECRET=" + "a" * 40)
    assert main(["--zip", str(path)]) == 1
    clean = tmp_path / "clean.zip"
    with zipfile.ZipFile(clean, "w") as z:
        z.writestr("grantfinder/README.md", "ok")
    assert main(["--zip", str(clean)]) == 0
