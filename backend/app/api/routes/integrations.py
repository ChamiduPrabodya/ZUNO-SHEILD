from fastapi import APIRouter
from pydantic import BaseModel, Field, HttpUrl

router = APIRouter(prefix="/integrations", tags=["integrations"])


class ConnectionCheck(BaseModel):
    endpoint: HttpUrl | None = None
    provider: str = Field(min_length=1, max_length=80)


@router.get("")
def list_integrations():
    return [
        {"id": "mock-university", "name": "University demo provider", "kind": "AI provider", "status": "Available", "details": "Safe local mock. Does not call an external AI service."},
        {"id": "openai-compatible", "name": "OpenAI-compatible provider", "kind": "AI provider", "status": "Not configured", "details": "No credential or endpoint configured."},
        {"id": "custom-backend", "name": "University backend API", "kind": "Company backend", "status": "Not configured", "details": "Connection requires an administrator-provided endpoint."},
        {"id": "approved-tools", "name": "Approved university tools", "kind": "Database operations", "status": "Available", "details": "Synthetic local records with authenticated student-level authorization."},
    ]


@router.post("/test")
def test_integration(payload: ConnectionCheck):
    if payload.provider.lower() in {"mock", "mock provider", "university demo"}:
        return {"connected": True, "provider": "safe_mock", "message": "Local mock provider is available."}
    return {"connected": False, "provider": payload.provider, "message": "No real external connection was attempted; configure an adapter and credentials on the backend first."}
