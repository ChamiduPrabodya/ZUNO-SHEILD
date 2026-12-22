import json
import uuid
from datetime import datetime, timezone

from app.database.connection import connect
from app.database.repositories import get_chatbot as get_scoped_chatbot, list_chatbots as list_scoped_chatbots
from app.database.schemas import ChatbotInput, PolicyConfig


def chatbot_dict(result):
    if not result:
        return None
    result = dict(result)
    result["integration_status"] = (
        "Local mock available" if result.get("provider", "").lower() in {"mock provider", "mock"}
        else "Not tested"
    )
    return result


def list_chatbots(organization_id: str):
    return [chatbot_dict(row) for row in list_scoped_chatbots(organization_id)]


def get_chatbot(chatbot_id: str, organization_id: str):
    return chatbot_dict(get_scoped_chatbot(organization_id, chatbot_id))


def get_gateway_chatbot_candidate(chatbot_id: str, untrusted_organization_id: str):
    return chatbot_dict(get_scoped_chatbot(untrusted_organization_id, chatbot_id))


def create_chatbot(organization_id: str, data: ChatbotInput):
    chatbot_id = f"bot_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()
    values = data.model_dump(mode="json")
    with connect() as db:
        if not db.execute("SELECT 1 FROM organizations WHERE id=? AND status='active'", (organization_id,)).fetchone():
            return None
        db.execute(
            "INSERT INTO chatbots (id,organization_id,name,description,environment,provider,model,integration_method,backend_endpoint,status,trusted_issuer,identity_audience,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (chatbot_id, organization_id, values["name"], values["description"], values["environment"],
             values["provider"], values["model"], values["integration_method"],
             str(values["backend_endpoint"]) if values["backend_endpoint"] else None,
             values["status"], values["trusted_issuer"], values["identity_audience"], created_at),
        )
        db.execute("INSERT INTO policies VALUES (?,?,?)", (organization_id, chatbot_id, PolicyConfig().model_dump_json()))
    return get_chatbot(chatbot_id, organization_id)


def update_chatbot(chatbot_id: str, organization_id: str, data: ChatbotInput):
    values = data.model_dump(mode="json")
    with connect() as db:
        cursor = db.execute(
            "UPDATE chatbots SET name=?,description=?,environment=?,provider=?,model=?,integration_method=?,backend_endpoint=?,status=?,trusted_issuer=?,identity_audience=? WHERE organization_id=? AND id=? AND status!='archived'",
            (values["name"], values["description"], values["environment"], values["provider"], values["model"],
             values["integration_method"], str(values["backend_endpoint"]) if values["backend_endpoint"] else None,
             values["status"], values["trusted_issuer"], values["identity_audience"], organization_id, chatbot_id),
        )
    return get_chatbot(chatbot_id, organization_id) if cursor.rowcount else None


def set_chatbot_status(chatbot_id: str, organization_id: str, status: str):
    if status not in {"active", "inactive"}:
        raise ValueError("Status must be active or inactive.")
    with connect() as db:
        cursor = db.execute(
            "UPDATE chatbots SET status=? WHERE organization_id=? AND id=? AND status!='archived'",
            (status, organization_id, chatbot_id),
        )
    return get_chatbot(chatbot_id, organization_id) if cursor.rowcount else None


def archive_chatbot(chatbot_id: str, organization_id: str) -> bool:
    with connect() as db:
        cursor = db.execute("UPDATE chatbots SET status='archived' WHERE organization_id=? AND id=? AND status!='archived'", (organization_id, chatbot_id))
    return cursor.rowcount == 1


def read_policy(chatbot_id: str, organization_id: str):
    with connect() as db:
        row = db.execute("SELECT config_json FROM policies WHERE organization_id=? AND chatbot_id=?", (organization_id, chatbot_id)).fetchone()
    return json.loads(row[0]) if row else None


def save_policy(chatbot_id: str, organization_id: str, config: PolicyConfig) -> bool:
    with connect() as db:
        if not db.execute("SELECT 1 FROM chatbots WHERE organization_id=? AND id=? AND status!='archived'", (organization_id, chatbot_id)).fetchone():
            return False
        db.execute("INSERT INTO policies VALUES (?,?,?) ON CONFLICT(organization_id,chatbot_id) DO UPDATE SET config_json=excluded.config_json", (organization_id, chatbot_id, config.model_dump_json()))
    return True
