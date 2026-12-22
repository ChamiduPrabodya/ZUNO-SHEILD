from fastapi import APIRouter, Depends, Query

from app.api.dependencies import tenant_roles
from app.database.repositories import list_events
from app.security.identity_context import AdminPrincipal

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("")
def list_audit_logs(chatbot_id: str | None = None, category: str | None = None, severity: str | None = None,
                    decision: str | None = None, date_from: str | None = None, date_to: str | None = None,
                    limit: int = Query(default=100, ge=1, le=500),
                    admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    return list_events(admin.organization_id, chatbot_id=chatbot_id, category=category, severity=severity,
                       decision=decision, date_from=date_from, date_to=date_to, limit=limit)
