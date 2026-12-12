from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.models.form import Form
from app.models.form_version import FormVersion
from app.models.field import Field
from app.models.conditional_rule import ConditionalRule
from app.models.share_link import ShareLink
from app.models.response_value import ResponseValue
from app.schemas.field import FieldResponse
from app.schemas.submission import (
    SubmissionCreate,
    SubmissionResult,
    PublicFormResponse,
    SubmissionDetail,
    AnswerResponse,
)
from app.routers.auth import get_current_user
from app.services.submission_service import (
    get_valid_share_link,
    submit_public_form,
    get_form_submissions,
)

from sqlalchemy import select
from sqlalchemy.orm import selectinload


router = APIRouter(tags=["Submissions"])


@router.get(
    "/public/forms/{slug}",
    response_model=PublicFormResponse,
)
def retrieve_public_form(
    slug: str,
    db: Session = Depends(get_db),
):
    link = get_valid_share_link(db, slug)

    if link is None:
        raise HTTPException(404, "Form link is invalid or expired")

    version = link.form_version
    form = version.form

    fields = sorted(
        version.fields,
        key=lambda field: field.display_order,
    )

    field_ids = [field.id for field in fields]

    rules = []
    if field_ids:
        rules = db.scalars(
            select(ConditionalRule)
            .where(
                ConditionalRule.trigger_field_id.in_(field_ids),
                ConditionalRule.target_field_id.in_(field_ids),
            )
            .order_by(ConditionalRule.id)
        ).all()

    return {
        "form_id": form.id,
        "title": form.title,
        "description": form.description,
        "version_number": version.version_number,
        "fields": fields,
        "rules": rules,
    }


@router.post(
    "/public/forms/{slug}/submissions",
    response_model=SubmissionResult,
    status_code=status.HTTP_201_CREATED,
)
def create_public_submission(
    slug: str,
    data: SubmissionCreate,
    db: Session = Depends(get_db),
):
    try:
        submission = submit_public_form(
            db,
            slug,
            data.answers,
            data.completion_time_seconds,
        )

        if submission is None:
            raise HTTPException(404, "Form link is invalid or expired")

        return submission

    except ValueError as error:
        raise HTTPException(422, str(error))


@router.get(
    "/forms/{form_id}/submissions",
    response_model=list[SubmissionDetail],
)
def list_form_submissions(
    form_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    form = db.scalar(
        select(Form.id).where(
            Form.id == form_id,
            Form.created_by == current_user.id,
        )
    )

    if form is None:
        raise HTTPException(404, "Form not found")

    submissions = get_form_submissions(
        db,
        form_id,
        current_user.id,
    )

    results = []

    for submission in submissions:
        results.append({
            "response_id": submission.response_id,
            "form_version_id": submission.form_version_id,
            "submitted_at": submission.submitted_at,
            "completion_time_seconds": submission.completion_time_seconds,
            "answers": [
                {
                    "field_id": answer.field_id,
                    "field_label": answer.field.label,
                    "value": answer.value,
                }
                for answer in submission.response_values
            ],
        })

    return results
