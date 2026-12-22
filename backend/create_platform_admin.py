"""Create the first Platform Administrator from an interactive local terminal.

Run after the database migrations: python create_platform_admin.py
No password is stored in source or printed; enter it at the terminal prompt.
"""

from getpass import getpass
import argparse

from app.database.connection import initialize_database
from app.services.admin_service import create_administrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the first ZUNO Shield Platform Administrator.")
    parser.add_argument("--visible-password", action="store_true",
                        help="type the password visibly if the terminal cannot accept hidden input")
    args = parser.parse_args()
    initialize_database()
    email = input("Platform administrator email: ").strip()
    prompt = "Password (12+ characters): "
    password = input(prompt) if args.visible_password else getpass(prompt)
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters.")
    confirmation_prompt = "Confirm password: "
    confirmation = input(confirmation_prompt) if args.visible_password else getpass(confirmation_prompt)
    if password != confirmation:
        raise SystemExit("Passwords do not match.")
    administrator = create_administrator(email, password, "platform_admin", None)
    if not administrator:
        raise SystemExit("That email is already registered.")
    print(f"Created Platform Administrator {administrator['email']}.")


if __name__ == "__main__":
    main()
