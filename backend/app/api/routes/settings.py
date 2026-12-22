from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.dependencies import tenant_roles
from app.security.identity_context import AdminPrincipal
from app.services.organization_service import get_settings, save_settings

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsInput(BaseModel):
    organization_name: str = Field(min_length=2, max_length=120)
    audit_retention_days: int = Field(ge=1, le=3650)
    gateway_environment: str = Field(pattern="^(Development|Staging|Production)$")


@router.get("")
def read_settings(admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    return {**get_settings(admin.organization_id), "credentials_mode": "Backend-managed; no provider credentials are stored by this prototype."}


@router.put("")
def update_settings(payload: SettingsInput,
                    admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    save_settings(admin.organization_id, payload.organization_name, payload.audit_retention_days, payload.gateway_environment)
    return read_settings(admin)
