from fastapi import APIRouter, HTTPException

from app.database.schemas import DemoIdentityRequest
from app.demo.identity_issuer import issue_demo_assertion
from app.services.chatbot_service import get_chatbot

router = APIRouter(prefix="/dev/identity-assertions", tags=["development identity"])


@router.post("/{chatbot_id}")
def create_development_assertion(chatbot_id: str, payload: DemoIdentityRequest):
    chatbot = get_chatbot(chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    if chatbot["status"] != "active":
        raise HTTPException(status_code=409, detail="Chatbot is inactive.")
    try:
        return issue_demo_assertion(chatbot, payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=404, detail="Development identity issuer is disabled.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
