
from copy import deepcopy
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from app.models.form import Form
from app.models.form_version import FormVersion
from app.models.field import Field
from app.models.field_option import FieldOption
from app.models.conditional_rule import ConditionalRule


def publish_form(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> FormVersion | None:

    form = db.scalar(
        select(Form)
        .where(
            Form.id == form_id,
            Form.created_by == user_id,
        )
        .with_for_update()
    )

    if form is None:
        return None

    if form.status == "archived":
        raise ValueError("Archived forms cannot be published")

    if form.status != "draft":
        raise ValueError("Form must be in draft status before publishing")

    version = db.scalar(
        select(FormVersion)
        .where(
            FormVersion.form_id == form.id,
            FormVersion.is_active.is_(True),
            FormVersion.published_at.is_(None),
        )
        .with_for_update()
    )

    if version is None:
        raise ValueError("No active draft version found")

    has_fields = db.scalar(
        select(Field.id)
        .where(Field.form_version_id == version.id)
        .limit(1)
    )

    if has_fields is None:
        raise ValueError("Add at least one field before publishing")

    try:
        version.published_at = datetime.now(timezone.utc)
        form.status = "published"

        db.commit()
        db.refresh(version)

        return version

    except Exception:
        db.rollback()
        raise


def get_form_versions(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> list[FormVersion] | None:

    owned_form = db.scalar(
        select(Form.id).where(
            Form.id == form_id,
            Form.created_by == user_id,
        )
    )

    if owned_form is None:
        return None

    statement = (
        select(FormVersion)
        .where(FormVersion.form_id == form_id)
        .order_by(FormVersion.version_number.desc())
    )

    return list(db.scalars(statement).all())


def create_draft_version(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> FormVersion | None:
    """
    Clone the latest published version into a new editable draft.
    Original fields, options, rules and submissions remain unchanged.
    """

    form = db.scalar(
        select(Form)
        .where(
            Form.id == form_id,
            Form.created_by == user_id,
        )
        .with_for_update()
    )

    if form is None:
        return None

    if form.status == "archived":
        raise ValueError("Archived forms cannot be edited")

    if form.status != "published":
        raise ValueError("Only published forms can create a new draft")

    latest_version = db.scalar(
        select(FormVersion)
        .options(selectinload(FormVersion.fields))
        .where(
            FormVersion.form_id == form.id,
            FormVersion.published_at.is_not(None),
        )
        .order_by(FormVersion.version_number.desc())
        .limit(1)
        .with_for_update()
    )

    if latest_version is None:
        raise ValueError("No published version found")

    try:
        old_fields = latest_version.fields

        old_field_ids = [field.id for field in old_fields]

        old_rules = []

        if old_field_ids:
            old_rules = list(
                db.scalars(
                    select(ConditionalRule).where(
                        ConditionalRule.trigger_field_id.in_(old_field_ids),
                        ConditionalRule.target_field_id.in_(old_field_ids),
                    )
                ).all()
            )

        # Deactivate the previous active version before creating
        # the new active draft, preserving the unique active index.
        latest_version.is_active = False
        db.flush()

        next_number = db.scalar(
            select(func.max(FormVersion.version_number))
            .where(FormVersion.form_id == form.id)
        ) or 0

        new_version = FormVersion(
            form_id=form.id,
            version_number=next_number + 1,
            is_active=True,
            published_at=None,
        )

        db.add(new_version)
        db.flush()

        field_id_map = {}

        # Clone fields and their options.
        for old_field in old_fields:
            new_field = Field(
                form_version_id=new_version.id,
                label=old_field.label,
                field_type=old_field.field_type,
                placeholder=old_field.placeholder,
                is_required=old_field.is_required,
                display_order=old_field.display_order,
                validation_config=deepcopy(old_field.validation_config),
            )

            db.add(new_field)
            db.flush()

            field_id_map[old_field.id] = new_field.id

            for old_option in old_field.options:
                db.add(
                    FieldOption(
                        field_id=new_field.id,
                        option_label=old_option.option_label,
                        option_value=old_option.option_value,
                        display_order=old_option.display_order,
                    )
                )

        # Clone conditional rules using the new field IDs.
        for old_rule in old_rules:
            db.add(
                ConditionalRule(
                    trigger_field_id=field_id_map[old_rule.trigger_field_id],
                    target_field_id=field_id_map[old_rule.target_field_id],
                    operator=old_rule.operator,
                    comparison_value=old_rule.comparison_value,
                    action=old_rule.action,
                )
            )

        form.status = "draft"

        db.commit()
        db.refresh(new_version)

        return new_version

    except Exception:
        db.rollback()
        raise
