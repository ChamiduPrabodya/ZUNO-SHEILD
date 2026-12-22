from fastapi import APIRouter, Header, HTTPException

from app.database.schemas import GatewayRequest
from app.security.identity_assertions import AssertionReplayError, IdentityBindingError, IdentityVerificationError, verify_identity_assertion
from app.database.repositories import get_gateway_chatbot
from app.services.gateway_service import process_gateway_request

router = APIRouter(prefix="/gateway", tags=["gateway"])


@router.post("/{chatbot_id}/chat")
def gateway_chat(
    chatbot_id: str,
    payload: GatewayRequest,
    identity_assertion: str | None = Header(default=None, alias="X-ZUNO-Identity-Assertion"),
    request_id: str | None = Header(default=None, alias="X-ZUNO-Request-Id"),
):
    chatbot = get_gateway_chatbot(chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    if not identity_assertion or not request_id:
        raise HTTPException(status_code=401, detail="Signed identity assertion and request ID are required.")
    try:
        identity = verify_identity_assertion(identity_assertion, request_id, chatbot)
    except AssertionReplayError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IdentityBindingError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except IdentityVerificationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    result, error = process_gateway_request(chatbot_id, payload.message, identity)
    if error:
        raise HTTPException(status_code=404 if error == "Chatbot not found." else 409, detail=error)
    return {"success": True, **result}
