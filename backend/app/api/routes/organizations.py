from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_current_admin, require_roles, tenant_roles
from app.database.schemas import AdminCreate, Administrator, Organization, OrganizationCreate, OrganizationStatus, OrganizationUpdate
from app.security.identity_context import AdminPrincipal
from app.services.admin_service import create_administrator, disable_administrator, list_organization_administrators
from app.services.organization_service import create_organization, get_organization, list_organizations, set_organization_status, update_organization_name

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=list[Organization])
def all_organizations(admin: AdminPrincipal = Depends(require_roles("platform_admin"))):
    del admin
    return list_organizations()


@router.post("", response_model=Organization, status_code=201)
def register_organization(payload: OrganizationCreate, admin: AdminPrincipal = Depends(require_roles("platform_admin"))):
    del admin
    organization = create_organization(payload.name, payload.slug)
    if not organization:
        raise HTTPException(status_code=409, detail="Organization slug is already in use.")
    return organization


@router.patch("/{organization_id}/status", response_model=Organization)
def change_organization_status(organization_id: str, payload: OrganizationStatus,
                               admin: AdminPrincipal = Depends(require_roles("platform_admin"))):
    del admin
    if not set_organization_status(organization_id, payload.status):
        raise HTTPException(status_code=404, detail="Organization not found.")
    return get_organization(organization_id)


@router.get("/me", response_model=Organization)
def current_organization(admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer"))):
    return get_organization(admin.organization_id)


@router.patch("/me", response_model=Organization)
def update_current_organization(payload: OrganizationUpdate,
                                admin: AdminPrincipal = Depends(tenant_roles("organization_owner"))):
    if not update_organization_name(admin.organization_id, payload.name):
        raise HTTPException(status_code=404, detail="Active organization not found.")
    return get_organization(admin.organization_id)


@router.get("/me/administrators", response_model=list[Administrator])
def current_organization_administrators(
    admin: AdminPrincipal = Depends(tenant_roles("organization_owner", "security_administrator", "viewer")),
):
    return list_organization_administrators(admin.organization_id)


@router.post("/me/administrators", response_model=Administrator, status_code=201)
def add_organization_administrator(
    payload: AdminCreate,
    admin: AdminPrincipal = Depends(tenant_roles("organization_owner")),
):
    if payload.role in {"organization_owner", "platform_admin"}:
        raise HTTPException(status_code=403, detail="Only a Platform Administrator can assign an Organization Owner.")
    created = create_administrator(payload.email, payload.password, payload.role, admin.organization_id)
    if not created:
        raise HTTPException(status_code=409, detail="Administrator email is already registered or organization is inactive.")
    return created


@router.post("/{organization_id}/administrators", response_model=Administrator, status_code=201)
def platform_add_organization_administrator(
    organization_id: str,
    payload: AdminCreate,
    admin: AdminPrincipal = Depends(require_roles("platform_admin")),
):
    del admin
    if payload.role == "platform_admin":
        raise HTTPException(status_code=422, detail="Platform Administrator accounts are created by the local bootstrap command.")
    created = create_administrator(payload.email, payload.password, payload.role, organization_id)
    if not created:
        raise HTTPException(status_code=404, detail="Active organization not found or email is already registered.")
    return created


@router.get("/{organization_id}/administrators", response_model=list[Administrator])
def platform_list_organization_administrators(
    organization_id: str,
    admin: AdminPrincipal = Depends(require_roles("platform_admin")),
):
    del admin
    if not get_organization(organization_id):
        raise HTTPException(status_code=404, detail="Organization not found.")
    return list_organization_administrators(organization_id)


@router.delete("/me/administrators/{administrator_id}", status_code=204)
def remove_organization_administrator(
    administrator_id: str,
    admin: AdminPrincipal = Depends(tenant_roles("organization_owner")),
):
    if administrator_id == admin.administrator_id:
        raise HTTPException(status_code=409, detail="Administrators cannot disable their own account.")
    if not disable_administrator(administrator_id, admin.organization_id):
        raise HTTPException(status_code=404, detail="Administrator not found in this organization.")
