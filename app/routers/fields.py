from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.field import (
    FieldCreate,
    FieldResponse,
    ReorderFieldsRequest,
)
from app.services.field_service import (
    add_field,
    delete_field,
    list_fields,
    reorder_fields,
)

router = APIRouter(tags=["Fields"])


@router.get(
    "/forms/{form_id}/fields",
    response_model=list[FieldResponse],
)
def get_form_fields(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return list_fields(
            db,
            form_id,
            current_user.id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.post(
    "/forms/{form_id}/fields",
    response_model=FieldResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_field(
    form_id: UUID,
    field_data: FieldCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return add_field(
            db,
            form_id,
            current_user.id,
            field_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.delete(
    "/fields/{field_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_field(
    field_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted = delete_field(
        db,
        field_id,
        current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Editable field not found",
        )


@router.patch(
    "/forms/{form_id}/reorder-fields",
    response_model=list[FieldResponse],
)
def change_field_order(
    form_id: UUID,
    request_data: ReorderFieldsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return reorder_fields(
            db,
            form_id,
            current_user.id,
            request_data.field_ids,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
