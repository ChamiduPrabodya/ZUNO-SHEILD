import json
import re
import uuid
from datetime import datetime, timezone

from app.database.connection import connect
from app.database.schemas import ChatbotInput, PolicyConfig


def chatbot_dict(row):
    result = dict(row)
    result["request_count"] = 0
    result["integration_status"] = (
        "Local mock available" if result.get("provider", "").lower() in {"mock provider", "mock"}
        else "Not tested"
    )
    return result


def list_chatbots():
    with connect() as db:
        rows = db.execute("SELECT * FROM chatbots ORDER BY created_at DESC").fetchall()
        counts = dict(db.execute("SELECT chatbot_id, COUNT(*) FROM events GROUP BY chatbot_id").fetchall())
    return [{**chatbot_dict(row), "request_count": counts.get(row["id"], 0)} for row in rows]


def get_chatbot(chatbot_id: str):
    with connect() as db:
        row = db.execute("SELECT * FROM chatbots WHERE id = ?", (chatbot_id,)).fetchone()
    return chatbot_dict(row) if row else None


def create_chatbot(data: ChatbotInput):
    chatbot_id = f"bot_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()
    values = data.model_dump(mode="json")
    if not values["organization_id"]:
        values["organization_id"] = "org_" + re.sub(r"[^a-z0-9]+", "-", values["organization"].lower()).strip("-")[:100]
    with connect() as db:
        db.execute(
            "INSERT INTO chatbots (id, name, organization, organization_id, trusted_issuer, identity_audience, description, environment, provider, model, integration_method, backend_endpoint, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (chatbot_id, values["name"], values["organization"], values["organization_id"], values["trusted_issuer"], values["identity_audience"], values["description"],
             values["environment"], values["provider"], values["model"], values["integration_method"],
             str(values["backend_endpoint"]) if values["backend_endpoint"] else None,
             values["status"], created_at),
        )
        db.execute("INSERT INTO policies VALUES (?, ?)", (chatbot_id, PolicyConfig().model_dump_json()))
    return get_chatbot(chatbot_id)


def update_chatbot(chatbot_id: str, data: ChatbotInput):
    values = data.model_dump(mode="json")
    if not values["organization_id"]:
        values["organization_id"] = "org_" + re.sub(r"[^a-z0-9]+", "-", values["organization"].lower()).strip("-")[:100]
    with connect() as db:
        cursor = db.execute(
            "UPDATE chatbots SET name=?, organization=?, organization_id=?, trusted_issuer=?, identity_audience=?, description=?, environment=?, provider=?, model=?, integration_method=?, backend_endpoint=?, status=? WHERE id=?",
            (values["name"], values["organization"], values["organization_id"], values["trusted_issuer"], values["identity_audience"], values["description"], values["environment"],
             values["provider"], values["model"], values["integration_method"],
             str(values["backend_endpoint"]) if values["backend_endpoint"] else None, values["status"], chatbot_id),
        )
        if cursor.rowcount:
            return get_chatbot(chatbot_id)
    return None


def delete_chatbot(chatbot_id: str):
    with connect() as db:
        cursor = db.execute("DELETE FROM chatbots WHERE id = ?", (chatbot_id,))
    return cursor.rowcount > 0


def read_policy(chatbot_id: str):
    with connect() as db:
        row = db.execute("SELECT config_json FROM policies WHERE chatbot_id = ?", (chatbot_id,)).fetchone()
    return json.loads(row[0]) if row else None


def save_policy(chatbot_id: str, config: PolicyConfig):
    with connect() as db:
        if not db.execute("SELECT 1 FROM chatbots WHERE id = ?", (chatbot_id,)).fetchone():
            return False
        db.execute("INSERT OR REPLACE INTO policies VALUES (?, ?)", (chatbot_id, config.model_dump_json()))
    return True
