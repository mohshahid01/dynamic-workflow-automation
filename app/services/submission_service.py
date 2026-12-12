
from datetime import datetime, timezone, date
from uuid import UUID
import math
import re

from pydantic import TypeAdapter, EmailStr, HttpUrl, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.form import Form
from app.models.form_version import FormVersion
from app.models.field import Field
from app.models.share_link import ShareLink
from app.models.submission import Submission
from app.models.response_value import ResponseValue
from app.models.conditional_rule import ConditionalRule

from app.services.rule_engine import (
    evaluate_field_states,
    is_empty,
)


def get_valid_share_link(db: Session, slug: str):
    """Return a valid, active, published share link."""

    statement = (
        select(ShareLink)
        .where(ShareLink.slug == slug)
        .options(
            selectinload(ShareLink.form_version)
            .selectinload(FormVersion.form),
            selectinload(ShareLink.form_version)
            .selectinload(FormVersion.fields)
            .selectinload(Field.options),
        )
    )

    link = db.scalar(statement)

    if link is None or not link.is_active:
        return None

    now = datetime.now(timezone.utc)
    expiry = link.expires_at

    if expiry is not None:
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= now:
            return None

    version = link.form_version

    if version is None or version.published_at is None:
        return None

    if version.form is None or version.form.status == "archived":
        return None

    return link


def validate_answer(field: Field, value) -> None:
    """Validate a submitted answer against its field type and configuration."""

    field_type = field.field_type
    config = field.validation_config or {}

    # --------------------------------------------------
    # 1. Validate basic data types
    # --------------------------------------------------

    if field_type in {
        "text", "textarea", "email", "date", "url", "phone"
    }:
        if not isinstance(value, str):
            raise ValueError(f"{field.label} must be text")

    elif field_type == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field.label} must be a number")

        if not math.isfinite(value):
            raise ValueError(f"{field.label} must be a finite number")

    elif field_type in {"select", "radio"}:
        if not isinstance(value, str):
            raise ValueError(
                f"{field.label} must have one selected option"
            )

    elif field_type == "checkbox":
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            raise ValueError(
                f"{field.label} must contain a list of selected options"
            )

    else:
        raise ValueError(f"Unsupported field type: {field_type}")

    # --------------------------------------------------
    # 2. Validate select, radio and checkbox options
    # --------------------------------------------------

    if field_type in {"select", "radio", "checkbox"}:
        allowed = {
            option.option_value
            for option in field.options
        }

        selected = value if isinstance(value, list) else [value]

        if len(selected) != len(set(selected)):
            raise ValueError(
                f"{field.label} contains duplicate selections"
            )

        if any(item not in allowed for item in selected):
            raise ValueError(
                f"Invalid option selected for {field.label}"
            )

    # --------------------------------------------------
    # 3. Validate string lengths
    # --------------------------------------------------

    if isinstance(value, str):
        min_length = config.get("min_length")
        max_length = config.get("max_length")

        if min_length is not None and len(value) < min_length:
            raise ValueError(
                f"{field.label} must contain at least "
                f"{min_length} characters"
            )

        if max_length is not None and len(value) > max_length:
            raise ValueError(
                f"{field.label} must contain no more than "
                f"{max_length} characters"
            )

    # --------------------------------------------------
    # 4. Validate numbers and numeric boundaries
    # --------------------------------------------------

    if field_type == "number":
        minimum = config.get("minimum")
        maximum = config.get("maximum")

        if minimum is not None and value < minimum:
            raise ValueError(
                f"{field.label} is below the minimum value of {minimum}"
            )

        if maximum is not None and value > maximum:
            raise ValueError(
                f"{field.label} exceeds the maximum value of {maximum}"
            )

    # --------------------------------------------------
    # 5. Validate email addresses
    # --------------------------------------------------

    if field_type == "email":
        try:
            TypeAdapter(EmailStr).validate_python(value)
        except ValidationError:
            raise ValueError(
                f"{field.label} must be a valid email address"
            )

    # --------------------------------------------------
    # 6. Validate URLs
    # --------------------------------------------------

    if field_type == "url":
        try:
            TypeAdapter(HttpUrl).validate_python(value)
        except ValidationError:
            raise ValueError(
                f"{field.label} must be a valid URL"
            )

    # --------------------------------------------------
    # 7. Validate dates and date boundaries
    # --------------------------------------------------

    if field_type == "date":
        try:
            submitted_date = date.fromisoformat(value)
        except ValueError:
            raise ValueError(
                f"{field.label} must use YYYY-MM-DD format"
            )

        minimum = config.get("minimum")
        maximum = config.get("maximum")

        if minimum is not None:
            minimum_date = date.fromisoformat(minimum)

            if submitted_date < minimum_date:
                raise ValueError(
                    f"{field.label} is earlier than the minimum date"
                )

        if maximum is not None:
            maximum_date = date.fromisoformat(maximum)

            if submitted_date > maximum_date:
                raise ValueError(
                    f"{field.label} is later than the maximum date"
                )

    # --------------------------------------------------
    # 8. Validate phone numbers
    # --------------------------------------------------

    if field_type == "phone":
        if not re.fullmatch(r"\+?[0-9\s().-]+", value):
            raise ValueError(
                f"{field.label} contains invalid phone characters"
            )

        digits = re.sub(r"\D", "", value)

        min_length = config.get("min_length", 7)
        max_length = config.get("max_length", 15)

        if not min_length <= len(digits) <= max_length:
            raise ValueError(
                f"{field.label} must contain between "
                f"{min_length} and {max_length} digits"
            )

    # --------------------------------------------------
    # 9. Validate checkbox selection limits
    # --------------------------------------------------

    if field_type == "checkbox":
        min_selections = config.get("min_selections")
        max_selections = config.get("max_selections")

        if (
            min_selections is not None
            and len(value) < min_selections
        ):
            raise ValueError(
                f"{field.label} requires at least "
                f"{min_selections} selections"
            )

        if (
            max_selections is not None
            and len(value) > max_selections
        ):
            raise ValueError(
                f"{field.label} allows at most "
                f"{max_selections} selections"
            )


def submit_public_form(
    db: Session,
    slug: str,
    answers: dict[UUID, object],
    completion_time_seconds: int | None = None,
):
    """Validate and store a public form submission."""

    link = get_valid_share_link(db, slug)

    if link is None:
        return None

    version = link.form_version
    fields = version.fields

    field_map = {
        field.id: field
        for field in fields
    }

    field_ids = set(field_map.keys())

    # --------------------------------------------------
    # 1. Reject fields outside this form version
    # --------------------------------------------------

    unknown_fields = set(answers.keys()) - field_ids

    if unknown_fields:
        raise ValueError(
            "Submission contains fields not belonging to this form"
        )

    # --------------------------------------------------
    # 2. Load conditional rules
    # --------------------------------------------------

    rules = []

    if field_ids:
        rules = db.scalars(
            select(ConditionalRule).where(
                ConditionalRule.trigger_field_id.in_(field_ids),
                ConditionalRule.target_field_id.in_(field_ids),
            )
        ).all()

    # --------------------------------------------------
    # 3. Evaluate conditional field states
    # --------------------------------------------------

    field_states = evaluate_field_states(
        field_ids=field_ids,
        rules=rules,
        answers=answers,
    )

    accepted_answers = {}

    # --------------------------------------------------
    # 4. Validate each field
    # --------------------------------------------------

    for field in fields:
        value = answers.get(field.id)
        state = field_states[field.id]

        visible = state["visible"]
        enabled = state["enabled"]
        empty = is_empty(value)

        # Hidden or disabled fields cannot receive values.
        if not visible or not enabled:
            if not empty:
                field_status = (
                    "hidden" if not visible else "disabled"
                )

                raise ValueError(
                    f"{field.label} cannot be submitted because "
                    f"it is {field_status}"
                )

            continue

        # Required validation.
        if (field.is_required or state.get('required', False)) and empty:
            raise ValueError(
                f"{field.label} is required"
            )

        # Optional empty fields do not need type validation.
        if empty:
            continue

        # Validate the submitted answer.
        validate_answer(field, value)

        accepted_answers[field.id] = value

    # --------------------------------------------------
    # 5. Store the submission and response values
    # --------------------------------------------------

    if (
        completion_time_seconds is not None
        and (
            isinstance(completion_time_seconds, bool)
            or not isinstance(completion_time_seconds, int)
            or completion_time_seconds < 0
        )
    ):
        raise ValueError(
            "Completion time must be a non-negative integer"
        )

    try:
        submission = Submission(
            form_version_id=version.id,
            completion_time_seconds=completion_time_seconds,
        )

        db.add(submission)
        db.flush()

        for field_id, value in accepted_answers.items():
            response_value = ResponseValue(
                submission_id=submission.response_id,
                field_id=field_id,
                value=value,
            )

            db.add(response_value)

        db.commit()
        db.refresh(submission)

        return submission

    except Exception:
        db.rollback()
        raise


def get_form_submissions(
    db: Session,
    form_id: UUID,
    user_id: UUID,
):
    """Return submissions belonging to a form owned by the user."""

    statement = (
        select(Submission)
        .join(
            FormVersion,
            Submission.form_version_id == FormVersion.id,
        )
        .join(
            Form,
            FormVersion.form_id == Form.id,
        )
        .where(
            Form.id == form_id,
            Form.created_by == user_id,
        )
        .options(
            selectinload(Submission.response_values)
            .selectinload(ResponseValue.field)
        )
        .order_by(Submission.submitted_at.desc())
    )

    return list(db.scalars(statement).all())
