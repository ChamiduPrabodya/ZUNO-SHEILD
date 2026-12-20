from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.database.connection import connect

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsInput(BaseModel):
    organization_name: str = Field(min_length=2, max_length=120)
    audit_retention_days: int = Field(ge=1, le=3650)
    gateway_environment: str = Field(pattern="^(Development|Staging|Production)$")


@router.get("")
def get_settings():
    with connect() as db:
        rows = dict(db.execute("SELECT key, value FROM settings").fetchall())
    return {"organization_name": rows.get("organization_name", "ZUNO Demo University"),
            "audit_retention_days": int(rows.get("audit_retention_days", "30")),
            "gateway_environment": rows.get("gateway_environment", "Development"),
            "credentials_mode": "Backend-managed; no provider credentials are stored by this prototype."}


@router.put("")
def update_settings(payload: SettingsInput):
    with connect() as db:
        for key, value in payload.model_dump().items():
            db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))
    return get_settings()
