"""Reset an existing Platform Administrator password interactively."""

import argparse
from getpass import getpass
import time

from app.database.connection import connect, initialize_database
from app.security.admin_auth import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset a Platform Administrator password.")
    parser.add_argument("--visible-password", action="store_true",
                        help="type the password visibly if the terminal cannot accept hidden input")
    args = parser.parse_args()
    initialize_database()
    email = input("Platform administrator email: ").strip().lower()
    prompt = "New password (12+ characters): "
    read_password = input if args.visible_password else getpass
    password = read_password(prompt)
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters.")
    confirmation = read_password("Confirm new password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")
    now = int(time.time())
    with connect() as db:
        admin = db.execute("SELECT id FROM administrators WHERE lower(email)=? AND role='platform_admin' AND status='active'", (email,)).fetchone()
        if not admin:
            raise SystemExit("No active Platform Administrator exists for that email in this database.")
        db.execute("UPDATE administrators SET password_hash=? WHERE id=?", (hash_password(password), admin["id"]))
        db.execute("UPDATE admin_sessions SET revoked_at=? WHERE administrator_id=? AND revoked_at IS NULL", (now, admin["id"]))
    print("Password reset. Sign in again with the new password.")


if __name__ == "__main__":
    main()
