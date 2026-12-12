from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.form import Form
from app.models.form_version import FormVersion
from app.models.field import Field
from app.models.field_option import FieldOption


def get_editable_draft_version(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> FormVersion | None:
    """Find the active, unpublished draft version of an owned form."""

    statement = (
        select(FormVersion)
        .join(Form, Form.id == FormVersion.form_id)
        .where(
            Form.id == form_id,
            Form.created_by == user_id,
            Form.status == "draft",
            FormVersion.is_active.is_(True),
            FormVersion.published_at.is_(None),
        )
    )

    return db.scalar(statement)


def list_fields(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> list[Field]:
    """List fields belonging to the user's active editable draft."""

    version = get_editable_draft_version(
        db, form_id, user_id
    )

    if version is None:
        raise ValueError("Editable draft form not found")

    statement = (
        select(Field)
        .options(selectinload(Field.options))
        .where(Field.form_version_id == version.id)
        .order_by(Field.display_order.asc())
    )

    return list(db.scalars(statement).all())


def add_field(
    db: Session,
    form_id: UUID,
    user_id: UUID,
    field_data,
) -> Field:
    """Add a field and its options to an editable draft version."""

    version = get_editable_draft_version(
        db, form_id, user_id
    )

    if version is None:
        raise ValueError("Editable draft form not found")

    try:
        existing_fields = db.scalars(
            select(Field).where(
                Field.form_version_id == version.id
            )
        ).all()

        new_field = Field(
            form_version_id=version.id,
            label=field_data.label.strip(),
            field_type=field_data.field_type,
            placeholder=field_data.placeholder,
            is_required=field_data.is_required,
	    display_order=max(
    	    (field.display_order for field in existing_fields),
    	    default=0
		) + 1,
            validation_config=field_data.validation_config,
        )

        db.add(new_field)
        db.flush()

        for index, option_data in enumerate(field_data.options):
            option = FieldOption(
                field_id=new_field.id,
                option_label=option_data.option_label.strip(),
                option_value=option_data.option_value.strip(),
                display_order=index,
            )
            db.add(option)

        db.commit()
        db.refresh(new_field)

        return new_field

    except Exception:
        db.rollback()
        raise


def delete_field(
    db: Session,
    field_id: UUID,
    user_id: UUID,
) -> bool:
    """Delete a field only from the user's active draft."""

    statement = (
        select(Field)
        .join(
            FormVersion,
            FormVersion.id == Field.form_version_id,
        )
        .join(Form, Form.id == FormVersion.form_id)
        .where(
            Field.id == field_id,
            Form.created_by == user_id,
            Form.status == "draft",
            FormVersion.is_active.is_(True),
            FormVersion.published_at.is_(None),
        )
    )

    field = db.scalar(statement)

    if field is None:
        return False

    try:
        options = db.scalars(
            select(FieldOption).where(
                FieldOption.field_id == field.id
            )
        ).all()

        for option in options:
            db.delete(option)

        db.delete(field)
        db.commit()

        return True

    except Exception:
        db.rollback()
        raise


def reorder_fields(
    db: Session,
    form_id: UUID,
    user_id: UUID,
    field_ids: list[UUID],
) -> list[Field]:
    """Reorder every field in an owned draft version."""

    version = get_editable_draft_version(
        db, form_id, user_id
    )

    if version is None:
        raise ValueError("Editable draft form not found")

    fields = list(
        db.scalars(
            select(Field).where(
                Field.form_version_id == version.id
            )
        ).all()
    )

    fields_by_id = {
        field.id: field for field in fields
    }

    requested_ids = set(field_ids)
    existing_ids = set(fields_by_id)

    if requested_ids != existing_ids:
        raise ValueError(
            "field_ids must contain every field in this form exactly once"
        )

    try:
        for position, field_id in enumerate(field_ids):
            fields_by_id[field_id].display_order = position

        db.commit()

        return [
            fields_by_id[field_id]
            for field_id in field_ids
        ]

    except Exception:
        db.rollback()
        raise
