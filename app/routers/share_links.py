import secrets
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field as PydanticField
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.connection import get_db
from app.models.user import User
from app.models.form import Form
from app.models.form_version import FormVersion
from app.models.share_link import ShareLink
from app.routers.auth import get_current_user


router = APIRouter(tags=["Share Links"])


class ShareLinkCreate(BaseModel):
    expires_at: datetime | None = None


class ShareLinkResponse(BaseModel):
    id: UUID
    form_version_id: UUID
    slug: str
    is_active: bool
    expires_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


@router.post(
    "/forms/{form_id}/share-links",
    response_model=ShareLinkResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_share_link(
    form_id: UUID,
    data: ShareLinkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = db.scalar(
        select(FormVersion)
        .join(Form, FormVersion.form_id == Form.id)
        .where(
            Form.id == form_id,
            Form.created_by == current_user.id,
            FormVersion.published_at.is_not(None),
        )
        .order_by(FormVersion.version_number.desc())
    )

    if version is None:
        raise HTTPException(404, "No published version found")

    if data.expires_at is not None:
        expiry = data.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= datetime.now(timezone.utc):
            raise HTTPException(422, "Expiration must be in the future")

    link = ShareLink(
        form_version_id=version.id,
        slug=secrets.token_urlsafe(32),
        expires_at=data.expires_at,
        is_active=True,
    )

    db.add(link)
    db.commit()
    db.refresh(link)

    return link


@router.get(
    "/forms/{form_id}/share-links",
    response_model=list[ShareLinkResponse],
)
def list_share_links(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    statement = (
        select(ShareLink)
        .join(FormVersion, ShareLink.form_version_id == FormVersion.id)
        .join(Form, FormVersion.form_id == Form.id)
        .where(
            Form.id == form_id,
            Form.created_by == current_user.id,
        )
        .order_by(ShareLink.created_at.desc())
    )

    return list(db.scalars(statement).all())


@router.patch("/share-links/{link_id}/deactivate")
def deactivate_share_link(
    link_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    link = db.scalar(
        select(ShareLink)
        .join(FormVersion, ShareLink.form_version_id == FormVersion.id)
        .join(Form, FormVersion.form_id == Form.id)
        .where(
            ShareLink.id == link_id,
            Form.created_by == current_user.id,
        )
    )

    if link is None:
        raise HTTPException(404, "Share link not found")

    link.is_active = False
    db.commit()

    return {"message": "Share link deactivated"}
