from fastapi import APIRouter, HTTPException, Response

from app.database.schemas import Chatbot, ChatbotInput
from app.services.chatbot_service import create_chatbot, delete_chatbot, get_chatbot, list_chatbots, update_chatbot

router = APIRouter(prefix="/chatbots", tags=["chatbots"])


@router.get("", response_model=list[Chatbot])
def all_chatbots():
    return list_chatbots()


@router.post("", response_model=Chatbot, status_code=201)
def register_chatbot(payload: ChatbotInput):
    return create_chatbot(payload)


@router.put("/{chatbot_id}", response_model=Chatbot)
def edit_chatbot(chatbot_id: str, payload: ChatbotInput):
    result = update_chatbot(chatbot_id, payload)
    if not result:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return result


@router.patch("/{chatbot_id}/status", response_model=Chatbot)
def set_chatbot_status(chatbot_id: str, status: str):
    current = get_chatbot(chatbot_id)
    if not current:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    if status not in {"active", "inactive"}:
        raise HTTPException(status_code=422, detail="Status must be active or inactive.")
    values = ChatbotInput(**{**current, "status": status})
    return update_chatbot(chatbot_id, values)


@router.delete("/{chatbot_id}", status_code=204)
def remove_chatbot(chatbot_id: str):
    if not delete_chatbot(chatbot_id):
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return Response(status_code=204)
