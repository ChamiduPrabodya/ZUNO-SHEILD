from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException

from app.api.dependencies import get_current_admin
from app.database.schemas import AdminLogin, Administrator
from app.security.admin_auth import InvalidCredentials, LoginThrottled, authenticate, revoke_session
from app.security.identity_context import AdminPrincipal

router = APIRouter(prefix="/auth", tags=["administrator authentication"])


@router.post("/login")
def login(payload: AdminLogin):
    try:
        token, expires_at, admin = authenticate(payload.email, payload.password)
    except InvalidCredentials as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except LoginThrottled as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return {"access_token": token, "token_type": "bearer", "expires_at": expires_at,
            "administrator": Administrator.model_validate(admin)}


@router.get("/me", response_model=Administrator)
def me(admin: AdminPrincipal = Depends(get_current_admin)):
    return {"id": admin.administrator_id, "organization_id": admin.organization_id,
            "email": admin.email, "role": admin.role, "status": "active",
            "created_at": datetime.now(timezone.utc)}


@router.post("/logout", status_code=204)
def logout(authorization: str | None = Header(default=None), admin: AdminPrincipal = Depends(get_current_admin)):
    del admin
    token = authorization[7:].strip() if authorization else ""
    revoke_session(token)
