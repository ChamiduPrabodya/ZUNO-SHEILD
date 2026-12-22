import hashlib
import secrets
import uuid
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.database.connection import connect
from app.security.identity_context import AdminPrincipal

password_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16)
SESSION_LIFETIME_SECONDS = 30 * 60
LOGIN_WINDOW_SECONDS = 15 * 60
MAX_LOGIN_FAILURES = 5


class InvalidCredentials(Exception):
    pass


class LoginThrottled(Exception):
    pass


class SessionInvalid(Exception):
    pass


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _email_key(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()


def _active_failures(db, email_key: str, now: int) -> int:
    return db.execute("SELECT COUNT(*) FROM auth_failures WHERE email_key=? AND occurred_at>=?", (email_key, now - LOGIN_WINDOW_SECONDS)).fetchone()[0]


def authenticate(email: str, password: str) -> tuple[str, int, dict]:
    normalized = email.strip().lower()
    email_key = _email_key(normalized)
    now = int(datetime.now(timezone.utc).timestamp())
    invalid = False
    throttled = False
    result = None
    with connect() as db:
        db.execute("DELETE FROM auth_failures WHERE occurred_at < ?", (now - LOGIN_WINDOW_SECONDS,))
        if _active_failures(db, email_key, now) >= MAX_LOGIN_FAILURES:
            throttled = True
            admin = None
        else:
            admin = db.execute(
            "SELECT a.*, o.status AS organization_status FROM administrators a "
            "LEFT JOIN organizations o ON o.id=a.organization_id WHERE lower(a.email)=?",
            (normalized,),
            ).fetchone()
            valid = admin is not None and admin["status"] == "active" and (admin["organization_id"] is None or admin["organization_status"] == "active")
            if not valid or not verify_password(admin["password_hash"] if admin else "", password):
                db.execute("INSERT INTO auth_failures VALUES (?,?)", (email_key, now))
                invalid = True
            else:
                db.execute("DELETE FROM auth_failures WHERE email_key=?", (email_key,))
                raw_token = secrets.token_urlsafe(48)
                token_hash = hashlib.sha256(raw_token.encode("ascii")).hexdigest()
                session_id = f"ses_{uuid.uuid4().hex}"
                expires_at = now + SESSION_LIFETIME_SECONDS
                db.execute("INSERT INTO admin_sessions VALUES (?,?,?,?,?,NULL)", (session_id, admin["id"], token_hash, now, expires_at))
                result = (raw_token, expires_at, dict(admin))
    if throttled:
        raise LoginThrottled("Too many failed sign-in attempts. Try again later.")
    if invalid:
        raise InvalidCredentials("Email or password is incorrect.")
    return result


def resolve_session(raw_token: str) -> AdminPrincipal:
    if not raw_token or len(raw_token) > 256:
        raise SessionInvalid("A valid administrator session is required.")
    token_hash = hashlib.sha256(raw_token.encode("ascii", errors="ignore")).hexdigest()
    now = int(datetime.now(timezone.utc).timestamp())
    with connect() as db:
        row = db.execute(
            "SELECT a.id,a.email,a.organization_id,a.role,a.status,o.status AS organization_status "
            "FROM admin_sessions s JOIN administrators a ON a.id=s.administrator_id "
            "LEFT JOIN organizations o ON o.id=a.organization_id "
            "WHERE s.token_hash=? AND s.revoked_at IS NULL AND s.expires_at>?",
            (token_hash, now),
        ).fetchone()
    if not row or row["status"] != "active" or (row["organization_id"] is not None and row["organization_status"] != "active"):
        raise SessionInvalid("Administrator session is invalid or expired.")
    return AdminPrincipal(row["id"], row["email"], row["organization_id"], row["role"])


def revoke_session(raw_token: str) -> None:
    if not raw_token:
        return
    token_hash = hashlib.sha256(raw_token.encode("ascii", errors="ignore")).hexdigest()
    now = int(datetime.now(timezone.utc).timestamp())
    with connect() as db:
        db.execute("UPDATE admin_sessions SET revoked_at=? WHERE token_hash=? AND revoked_at IS NULL", (now, token_hash))
