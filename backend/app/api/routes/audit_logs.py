from fastapi import APIRouter, Query

from app.database.connection import connect

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("")
def list_audit_logs(chatbot_id: str | None = None, category: str | None = None,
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
