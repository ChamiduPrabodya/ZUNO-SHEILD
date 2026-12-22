from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.dependencies import tenant_roles
from app.database.connection import connect
from app.security.identity_context import AdminPrincipal
from app.security.identity_keys import register_public_key, revoke_public_key

router = APIRouter(prefix="/identity-keys", tags=["trusted identity keys"])


class PublicKeyInput(BaseModel):
    issuer: str = Field(min_length=1, max_length=200)
    kid: str = Field(min_length=1, max_length=100)
    public_key_pem: str = Field(min_length=50, max_length=4096)
    active_from: int | None = None
    active_until: int | None = None


@router.get("")
def list_identity_keys(admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    with connect() as db:
        rows = db.execute("SELECT issuer,kid,active_from,active_until,revoked,source FROM trusted_identity_keys WHERE organization_id=? ORDER BY issuer,kid", (admin.organization_id,)).fetchall()
    return [dict(row) for row in rows]


@router.post("", status_code=201)
def add_identity_key(payload: PublicKeyInput,
                     admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    try:
        register_public_key(admin.organization_id, payload.issuer, payload.kid, payload.public_key_pem,
                            active_from=payload.active_from, active_until=payload.active_until)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"issuer": payload.issuer, "kid": payload.kid, "status": "trusted"}


@router.delete("/{issuer}/{kid}", status_code=204)
def remove_identity_key(issuer: str, kid: str,
                        admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator"))):
    if not revoke_public_key(admin.organization_id, issuer, kid):
        raise HTTPException(status_code=404, detail="Trusted key not found in this organization.")
