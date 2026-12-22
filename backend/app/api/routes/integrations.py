from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, HttpUrl

from app.api.dependencies import tenant_roles
from app.database.connection import connect
from app.security.identity_context import AdminPrincipal

router = APIRouter(prefix="/integrations", tags=["integrations"])


class ConnectionCheck(BaseModel):
    endpoint: HttpUrl | None = None
    provider: str = Field(min_length=1, max_length=80)


@router.get("")
def list_integrations(admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    with connect() as db:
        rows = db.execute("SELECT id,kind,name,config_json,created_at FROM integrations WHERE organization_id=? ORDER BY created_at", (admin.organization_id,)).fetchall()
    registered = [{"id": row["id"], "name": row["name"], "kind": row["kind"], "status": "Configured", "details": "Organization-scoped configuration.", "configuration": row["config_json"]} for row in rows]
    return registered + [
        {"id": "mock-university", "name": "University demo provider", "kind": "AI provider", "status": "Available", "details": "Safe local mock. Does not call an external AI service."},
        {"id": "openai-compatible", "name": "OpenAI-compatible provider", "kind": "AI provider", "status": "Not configured", "details": "No credential or endpoint configured."},
        {"id": "custom-backend", "name": "Custom backend API", "kind": "Company backend", "status": "Not configured", "details": "Connection requires an administrator-provided endpoint."},
    ]


@router.post("/test")
def test_integration(payload: ConnectionCheck,
                     admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    del admin
    if payload.provider.lower() in {"mock", "mock provider", "university demo"}:
        return {"connected": True, "provider": "safe_mock", "message": "Local mock provider is available."}
    return {"connected": False, "provider": payload.provider, "message": "No real external connection was attempted; configure an adapter and credentials on the backend first."}
