from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.membership import Membership
from app.models.organization import Organization
from app.models.user import User
from app.schemas.workspace import (
    WorkspaceCreateRequest,
    WorkspaceMemberResponse,
    WorkspaceResponse,
    WorkspaceUpdateRequest,
)


def create_workspace(db: Session, user: User, payload: WorkspaceCreateRequest) -> WorkspaceResponse:
    """Create an organization and assign the creator as OWNER in one transaction."""
    existing = db.scalar(select(Organization).where(Organization.slug == payload.slug))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Workspace slug already exists.",
        )

    org = Organization(
        name=payload.name.strip(),
        slug=payload.slug,
        business_type=payload.business_type.strip(),
    )
    db.add(org)
    try:
        db.flush()
        membership = Membership(
            organization_id=org.id,
            user_id=user.id,
            role="OWNER",
        )
        db.add(membership)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not create workspace due to a conflict.",
        )
    except Exception:
        db.rollback()
        raise

    db.refresh(org)
    return WorkspaceResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        business_type=org.business_type,
        role="OWNER",
        created_at=org.created_at,
        updated_at=org.updated_at,
    )


def list_user_workspaces(db: Session, user: User) -> list[WorkspaceResponse]:
    """Return only workspaces where the current user holds a membership."""
    rows = db.execute(
        select(Organization, Membership.role)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user.id)
        .order_by(Organization.created_at.asc())
    ).all()
    return [
        WorkspaceResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            business_type=org.business_type,
            role=role,
            created_at=org.created_at,
            updated_at=org.updated_at,
        )
        for org, role in rows
    ]


def get_workspace_detail(db: Session, membership: Membership) -> WorkspaceResponse:
    """Return workspace details for an already-verified membership."""
    org = db.scalar(select(Organization).where(Organization.id == membership.organization_id))
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")
    return WorkspaceResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        business_type=org.business_type,
        role=membership.role,
        created_at=org.created_at,
        updated_at=org.updated_at,
    )


def update_workspace(
    db: Session, membership: Membership, payload: WorkspaceUpdateRequest
) -> WorkspaceResponse:
    """Update workspace fields (caller must already pass OWNER/ADMIN RBAC)."""
    org = db.scalar(select(Organization).where(Organization.id == membership.organization_id))
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")
    if payload.name is not None:
        org.name = payload.name.strip()
    if payload.business_type is not None:
        org.business_type = payload.business_type.strip()
    db.commit()
    db.refresh(org)
    return WorkspaceResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        business_type=org.business_type,
        role=membership.role,
        created_at=org.created_at,
        updated_at=org.updated_at,
    )


def list_workspace_members(db: Session, workspace_id: UUID) -> list[WorkspaceMemberResponse]:
    """List members of a workspace (caller must already hold workspace membership)."""
    rows = db.execute(
        select(User, Membership)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.organization_id == workspace_id)
        .order_by(Membership.created_at.asc())
    ).all()
    return [
        WorkspaceMemberResponse(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=membership.role,
            joined_at=membership.created_at,
        )
        for user, membership in rows
    ]
