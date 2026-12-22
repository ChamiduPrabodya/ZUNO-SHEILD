from fastapi import APIRouter, Depends, Query

from app.api.dependencies import tenant_roles
from app.database.connection import connect
from app.database.repositories import list_events
from app.security.identity_context import AdminPrincipal

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/summary")
def monitoring_summary(admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    with connect() as db:
        total_chatbots, active_chatbots = db.execute("SELECT COUNT(*), COALESCE(SUM(status='active'), 0) FROM chatbots WHERE organization_id=? AND status!='archived'", (admin.organization_id,)).fetchone()
        total, threats, blocked, review, redacted, latency = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(category != 'NORMAL_REQUEST'), 0), COALESCE(SUM(decision='BLOCK'), 0), COALESCE(SUM(decision='REVIEW'), 0), COALESCE(SUM(decision='REDACT'), 0), COALESCE(AVG(latency_ms), 0) FROM events WHERE organization_id=?", (admin.organization_id,)
        ).fetchone()
        distribution = {row[0]: row[1] for row in db.execute("SELECT category, COUNT(*) FROM events WHERE organization_id=? GROUP BY category", (admin.organization_id,))}
    return {"registered_chatbots": total_chatbots, "active_chatbots": active_chatbots, "requests_processed": total,
            "threats_detected": threats, "requests_blocked": blocked, "requests_for_review": review,
            "redacted_responses": redacted, "average_gateway_latency_ms": round(latency, 3), "threat_distribution": distribution}


@router.get("/events")
def monitoring_events(chatbot_id: str | None = None, category: str | None = None, severity: str | None = None,
                      decision: str | None = None, date_from: str | None = None, date_to: str | None = None,
                      limit: int = Query(default=100, ge=1, le=500),
                      admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    return list_events(admin.organization_id, chatbot_id=chatbot_id, category=category, severity=severity,
                       decision=decision, date_from=date_from, date_to=date_to, limit=limit)
