"""Tenant-scoped SQL access helpers. Callers must pass a resolved tenant ID."""

from app.database.connection import connect


def get_organization(organization_id: str):
    with connect() as db:
        row = db.execute("SELECT * FROM organizations WHERE id=?", (organization_id,)).fetchone()
    return dict(row) if row else None


def get_chatbot(organization_id: str, chatbot_id: str):
    with connect() as db:
        row = db.execute(
            "SELECT c.*,o.name AS organization FROM chatbots c JOIN organizations o ON o.id=c.organization_id "
            "WHERE c.organization_id=? AND c.id=?",
            (organization_id, chatbot_id),
        ).fetchone()
    return dict(row) if row else None


def get_gateway_chatbot_candidate(organization_id: str, chatbot_id: str):
    """Untrusted assertion routing claim selects a candidate only; verifier authenticates it."""
    return get_chatbot(organization_id, chatbot_id)


def get_gateway_chatbot(chatbot_id: str):
    """Resolve gateway path globally; chatbot IDs are random and claims are verified next."""
    with connect() as db:
        row = db.execute("SELECT c.*,o.name AS organization FROM chatbots c JOIN organizations o ON o.id=c.organization_id WHERE c.id=?", (chatbot_id,)).fetchone()
    return dict(row) if row else None


def list_chatbots(organization_id: str):
    with connect() as db:
        rows = db.execute(
            "SELECT c.*,o.name AS organization,COUNT(e.id) AS request_count FROM chatbots c "
            "JOIN organizations o ON o.id=c.organization_id LEFT JOIN events e "
            "ON e.organization_id=c.organization_id AND e.chatbot_id=c.id "
            "WHERE c.organization_id=? AND c.status!='archived' GROUP BY c.id ORDER BY c.created_at DESC",
            (organization_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def list_events(organization_id: str, *, chatbot_id: str | None = None, category: str | None = None,
                severity: str | None = None, decision: str | None = None, date_from: str | None = None,
                date_to: str | None = None, limit: int = 100):
    clauses = ["organization_id=?"]
    params: list[object] = [organization_id]
    for column, value in (("chatbot_id", chatbot_id), ("category", category), ("severity", severity), ("decision", decision)):
        if value:
            clauses.append(f"{column}=?")
            params.append(value)
    if date_from:
        clauses.append("timestamp>=?")
        params.append(date_from)
    if date_to:
        clauses.append("timestamp<?")
        params.append(date_to + "T23:59:59.999999")
    params.append(limit)
    sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY timestamp DESC LIMIT ?"
    with connect() as db:
        rows = db.execute(sql, params).fetchall()
    return [dict(row) for row in rows]
