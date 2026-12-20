from fastapi import APIRouter, Query

from app.database.connection import connect

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/summary")
def monitoring_summary():
    with connect() as db:
        total_chatbots, active_chatbots = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(status='active'), 0) FROM chatbots"
        ).fetchone()
        total, threats, blocked, review, redacted, latency = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(category != 'NORMAL_REQUEST'), 0), COALESCE(SUM(decision='BLOCK'), 0), COALESCE(SUM(decision='REVIEW'), 0), COALESCE(SUM(decision='REDACT'), 0), COALESCE(AVG(latency_ms), 0) FROM events"
        ).fetchone()
        distribution = {row[0]: row[1] for row in db.execute("SELECT category, COUNT(*) FROM events GROUP BY category")}
    return {"registered_chatbots": total_chatbots, "active_chatbots": active_chatbots,
            "requests_processed": total, "threats_detected": threats, "requests_blocked": blocked,
            "requests_for_review": review, "redacted_responses": redacted,
            "average_gateway_latency_ms": round(latency, 3), "threat_distribution": distribution}


@router.get("/events")
def monitoring_events(chatbot_id: str | None = None, category: str | None = None,
                      severity: str | None = None, decision: str | None = None,
                      date_from: str | None = None, date_to: str | None = None,
                      limit: int = Query(default=100, ge=1, le=500)):
    clauses, params = [], []
    for column, value in (("chatbot_id", chatbot_id), ("category", category), ("severity", severity), ("decision", decision)):
        if value:
            clauses.append(f"{column} = ?")
            params.append(value)
    if date_from:
        clauses.append("timestamp >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("timestamp < ?")
        params.append(date_to + "T23:59:59.999999")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with connect() as db:
        rows = db.execute(f"SELECT * FROM events{where} ORDER BY timestamp DESC LIMIT ?", (*params, limit)).fetchall()
    return [dict(row) for row in rows]
