from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import tenant_roles
from app.database.schemas import PolicyConfig
from app.security.identity_context import AdminPrincipal
from app.services.chatbot_service import read_policy, save_policy

router = APIRouter(prefix="/chatbots/{chatbot_id}/policy", tags=["policies"])


@router.get("")
def get_policy(chatbot_id: str, admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    result = read_policy(chatbot_id, admin.organization_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return result


@router.put("")
def update_policy(chatbot_id: str, payload: PolicyConfig,
                  admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    if not save_policy(chatbot_id, admin.organization_id, payload):
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return payload
