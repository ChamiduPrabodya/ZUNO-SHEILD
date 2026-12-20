from fastapi import APIRouter, HTTPException

from app.database.schemas import PolicyConfig
from app.services.chatbot_service import read_policy, save_policy

router = APIRouter(prefix="/chatbots/{chatbot_id}/policy", tags=["policies"])


@router.get("")
def get_policy(chatbot_id: str):
    result = read_policy(chatbot_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return result


@router.put("")
def update_policy(chatbot_id: str, payload: PolicyConfig):
    if not save_policy(chatbot_id, payload):
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return payload
