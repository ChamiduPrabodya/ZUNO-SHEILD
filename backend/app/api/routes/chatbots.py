from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.dependencies import tenant_roles
from app.database.schemas import Chatbot, ChatbotInput
from app.security.identity_context import AdminPrincipal
from app.services.chatbot_service import archive_chatbot, create_chatbot, get_chatbot, list_chatbots, set_chatbot_status as update_chatbot_status, update_chatbot

router = APIRouter(prefix="/chatbots", tags=["chatbots"])


@router.get("", response_model=list[Chatbot])
def all_chatbots(admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    return list_chatbots(admin.organization_id)


@router.post("", response_model=Chatbot, status_code=201)
def register_chatbot(payload: ChatbotInput, admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    return create_chatbot(admin.organization_id, payload)


@router.put("/{chatbot_id}", response_model=Chatbot)
def edit_chatbot(chatbot_id: str, payload: ChatbotInput,
                 admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    result = update_chatbot(chatbot_id, admin.organization_id, payload)
    if not result:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return result


@router.patch("/{chatbot_id}/status", response_model=Chatbot)
def set_chatbot_status(chatbot_id: str, status: str,
                       admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    if status not in {"active", "inactive"}:
        raise HTTPException(status_code=422, detail="Status must be active or inactive.")
    result = update_chatbot_status(chatbot_id, admin.organization_id, status)
    if not result:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return result


@router.delete("/{chatbot_id}", status_code=204)
def remove_chatbot(chatbot_id: str,
                   admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    if not archive_chatbot(chatbot_id, admin.organization_id):
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return Response(status_code=204)
