from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.routes import audit_logs, auth, chatbots, dev_identity, gateway, identity_keys, integrations, monitoring, organizations, policies, settings
from app.security.analyzer import analyze_prompt
from app.security.validator import validate_dataset


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(identity_keys.router)
api_router.include_router(chatbots.router)
api_router.include_router(gateway.router)
api_router.include_router(dev_identity.router)
api_router.include_router(policies.router)
api_router.include_router(monitoring.router)
api_router.include_router(audit_logs.router)
api_router.include_router(integrations.router)
api_router.include_router(settings.router)


@api_router.get("/dataset/validate")
def dataset_validate():
    return validate_dataset()


@api_router.get("/system/status")
def system_status():
    return {
        "platform": "ZUNO Shield", "version": "0.2.0", "environment": "prototype",
        "status": "operational",
        "services": {"api_gateway": "operational", "security_core": "operational",
                     "database": "operational", "ai_provider": "mock"},
        "message": "ZUNO Shield API is responding. The university demo uses a safe mock provider.",
    }


@api_router.post("/security/analyze")
def security_analyze(request: AnalyzeRequest):
    return {"success": True, "analysis": analyze_prompt(request.text)}
