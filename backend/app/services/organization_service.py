import uuid
from datetime import datetime, timezone

from app.database.connection import connect


def create_organization(name: str, slug: str):
    organization_id = f"org_{uuid.uuid4().hex[:16]}"
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        with connect() as db:
            db.execute("INSERT INTO organizations (id,name,slug,status,created_at) VALUES (?,?,?,'active',?)", (organization_id, name.strip(), slug.strip().lower(), created_at))
            db.execute("INSERT INTO organization_settings VALUES (?,?,?)", (organization_id, "audit_retention_days", "30"))
    except Exception as exc:
        if "UNIQUE constraint failed: organizations.slug" in str(exc):
            return None
        raise
    return get_organization(organization_id)


def get_organization(organization_id: str):
    with connect() as db:
        row = db.execute("SELECT * FROM organizations WHERE id=?", (organization_id,)).fetchone()
    return dict(row) if row else None


def get_by_slug(slug: str):
    with connect() as db:
        row = db.execute("SELECT * FROM organizations WHERE slug=?", (slug.lower(),)).fetchone()
    return dict(row) if row else None


def list_organizations():
    with connect() as db:
        rows = db.execute("SELECT * FROM organizations ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


def set_organization_status(organization_id: str, status: str) -> bool:
    with connect() as db:
        result = db.execute("UPDATE organizations SET status=? WHERE id=?", (status, organization_id))
    return result.rowcount == 1


def update_organization_name(organization_id: str, name: str) -> bool:
    with connect() as db:
        result = db.execute("UPDATE organizations SET name=? WHERE id=? AND status='active'", (name.strip(), organization_id))
    return result.rowcount == 1


def get_settings(organization_id: str):
    with connect() as db:
        org = db.execute("SELECT name FROM organizations WHERE id=?", (organization_id,)).fetchone()
        if not org:
            return None
        rows = dict(db.execute("SELECT key,value FROM organization_settings WHERE organization_id=?", (organization_id,)).fetchall())
    return {"organization_name": org[0], "audit_retention_days": int(rows.get("audit_retention_days", "30")),
            "gateway_environment": rows.get("gateway_environment", "Development"),
            "credentials_mode": "Backend-managed; no provider credentials are stored by this prototype."}


def save_settings(organization_id: str, name: str, retention_days: int, environment: str) -> bool:
    with connect() as db:
        cursor = db.execute("UPDATE organizations SET name=? WHERE id=? AND status='active'", (name.strip(), organization_id))
        if cursor.rowcount != 1:
            return False
        db.execute("INSERT INTO organization_settings VALUES (?,?,?) ON CONFLICT(organization_id,key) DO UPDATE SET value=excluded.value", (organization_id, "audit_retention_days", str(retention_days)))
        db.execute("INSERT INTO organization_settings VALUES (?,?,?) ON CONFLICT(organization_id,key) DO UPDATE SET value=excluded.value", (organization_id, "gateway_environment", environment))
    return True
