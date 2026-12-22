from collections.abc import Callable

from fastapi import Depends, Header, HTTPException

from app.security.admin_auth import SessionInvalid, resolve_session
from app.security.identity_context import AdminPrincipal


def _bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Administrator bearer session required.", headers={"WWW-Authenticate": "Bearer"})
    return authorization[7:].strip()


def get_current_admin(authorization: str | None = Header(default=None)) -> AdminPrincipal:
    try:
        return resolve_session(_bearer_token(authorization))
    except SessionInvalid as exc:
        raise HTTPException(status_code=401, detail=str(exc), headers={"WWW-Authenticate": "Bearer"}) from exc


def require_roles(*roles: str) -> Callable:
    def dependency(admin: AdminPrincipal = Depends(get_current_admin)) -> AdminPrincipal:
        if admin.role not in roles:
            raise HTTPException(status_code=403, detail="Administrator role does not permit this operation.")
        return admin
    return dependency


def tenant_roles(*roles: str) -> Callable:
    permitted = tuple(role for role in roles if role != "platform_admin")

    def dependency(admin: AdminPrincipal = Depends(require_roles(*permitted))) -> AdminPrincipal:
        if not admin.organization_id:
            raise HTTPException(status_code=403, detail="This operation requires an organization-scoped administrator account.")
        return admin
    return dependency
