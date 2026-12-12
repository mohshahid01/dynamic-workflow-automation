
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.form import (
    FormCreate,
    FormUpdate,
    FormResponse,
    FormVersionResponse,
)
from app.services.form_service import (
    create_form,
    get_user_forms,
    get_form_by_id,
    update_form,
    archive_form,
)
from app.services.version_service import (
    publish_form,
    get_form_versions,
    create_draft_version,
)
router = APIRouter(
    prefix="/forms",
    tags=["Forms"],
)
@router.get(
    "/{form_id}/versions",
    response_model=list[FormVersionResponse],
)
def list_form_versions(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    versions = get_form_versions(
        db,
        form_id,
        current_user.id,
    )

    if versions is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Form not found",
        )

    return versions


@router.post(
    "/{form_id}/publish",
    response_model=FormVersionResponse,
)
def publish_existing_form(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        version = publish_form(
            db,
            form_id,
            current_user.id,
        )

        if version is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Form not found",
            )

        return version

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
@router.post(
    "/{form_id}/create-draft",
    response_model=FormVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_draft(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        version = create_draft_version(
            db,
            form_id,
            current_user.id,
        )

        if version is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Form not found",
            )

        return version

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )

@router.post(
    "",
    response_model=FormResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_form(
    form_data: FormCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_form(db, current_user.id, form_data)


@router.get(
    "",
    response_model=list[FormResponse],
)
def list_forms(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_forms(db, current_user.id)


@router.get(
    "/{form_id}",
    response_model=FormResponse,
)
def retrieve_form(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    form = get_form_by_id(db, form_id, current_user.id)

    if form is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Form not found",
        )

    return form


@router.put(
    "/{form_id}",
    response_model=FormResponse,
)
def edit_form(
    form_id: UUID,
    form_data: FormUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        form = update_form(
            db,
            form_id,
            current_user.id,
            form_data,
        )

        if form is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Form not found",
            )

        return form

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.patch(
    "/{form_id}/archive",
    response_model=FormResponse,
)
def archive_existing_form(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        form = archive_form(
            db,
            form_id,
            current_user.id,
        )

        if form is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Form not found",
            )

        return form

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
