import uuid
from datetime import datetime, timezone

from app.database.connection import connect
from app.security.admin_auth import hash_password


def create_administrator(email: str, password: str, role: str, organization_id: str | None):
    administrator_id = f"adm_{uuid.uuid4().hex[:16]}"
    created_at = datetime.now(timezone.utc).isoformat()
    password_hash = hash_password(password)
    with connect() as db:
        if organization_id is not None and not db.execute("SELECT 1 FROM organizations WHERE id=? AND status='active'", (organization_id,)).fetchone():
            return None
        try:
            db.execute("INSERT INTO administrators VALUES (?,?,?,? ,?,'active',?)", (administrator_id, organization_id, email.strip().lower(), password_hash, role, created_at))
        except Exception as exc:
            if "UNIQUE constraint failed: administrators.email" in str(exc):
                return None
            raise
    return get_administrator(administrator_id)


def get_administrator(administrator_id: str):
    with connect() as db:
        row = db.execute("SELECT id,organization_id,email,role,status,created_at FROM administrators WHERE id=?", (administrator_id,)).fetchone()
    return dict(row) if row else None


def list_organization_administrators(organization_id: str):
    with connect() as db:
        rows = db.execute("SELECT id,organization_id,email,role,status,created_at FROM administrators WHERE organization_id=? ORDER BY created_at", (organization_id,)).fetchall()
    return [dict(row) for row in rows]


def disable_administrator(administrator_id: str, organization_id: str) -> bool:
    with connect() as db:
        result = db.execute("UPDATE administrators SET status='disabled' WHERE id=? AND organization_id=?", (administrator_id, organization_id))
        if result.rowcount:
            db.execute("UPDATE admin_sessions SET revoked_at=? WHERE administrator_id=? AND revoked_at IS NULL", (int(datetime.now(timezone.utc).timestamp()), administrator_id))
    return result.rowcount == 1
