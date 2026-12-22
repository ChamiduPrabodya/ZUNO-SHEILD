from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import tenant_roles
from app.database.schemas import DemoIdentityRequest
from app.security.identity_context import AdminPrincipal
from app.demo.identity_issuer import issue_demo_assertion
from app.database.repositories import get_gateway_chatbot

router = APIRouter(prefix="/dev/identity-assertions", tags=["development identity"])


@router.post("/{chatbot_id}")
def create_development_assertion(chatbot_id: str, payload: DemoIdentityRequest,
                                 admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    chatbot = get_gateway_chatbot(chatbot_id)
    if not chatbot or chatbot["organization_id"] != admin.organization_id:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    if chatbot["status"] != "active":
        raise HTTPException(status_code=409, detail="Chatbot is inactive.")
    try:
        return issue_demo_assertion(chatbot, payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=404, detail="Development identity issuer is disabled.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
