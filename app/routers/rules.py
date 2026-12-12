from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.schemas.conditional_rule import (
    ConditionalRuleCreate,
    ConditionalRuleResponse,
)
from app.routers.auth import get_current_user
from app.services.rule_service import (
    get_editable_version,
    list_rules,
    create_rule,
    update_rule,
    delete_rule,
)


router = APIRouter(
    prefix="/forms/{form_id}/rules",
    tags=["Conditional Rules"],
)


def get_version_or_raise(
    db: Session,
    form_id: UUID,
    current_user: User,
):
    try:
        return get_editable_version(
            db,
            form_id,
            current_user.id,
        )
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.get(
    "",
    response_model=list[ConditionalRuleResponse],
)
def get_form_rules(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = get_version_or_raise(db, form_id, current_user)
    return list_rules(db, version.id)


@router.post(
    "",
    response_model=ConditionalRuleResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_form_rule(
    form_id: UUID,
    data: ConditionalRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = get_version_or_raise(db, form_id, current_user)

    try:
        return create_rule(db, version.id, data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )


@router.put(
    "/{rule_id}",
    response_model=ConditionalRuleResponse,
)
def edit_form_rule(
    form_id: UUID,
    rule_id: UUID,
    data: ConditionalRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = get_version_or_raise(db, form_id, current_user)

    try:
        return update_rule(db, version.id, rule_id, data)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )


@router.delete(
    "/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_form_rule(
    form_id: UUID,
    rule_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = get_version_or_raise(db, form_id, current_user)

    try:
        delete_rule(db, version.id, rule_id)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    return None
