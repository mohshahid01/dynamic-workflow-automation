
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.form import Form
from app.models.form_version import FormVersion


def create_form(db: Session, user_id: UUID, form_data) -> Form:
    """Create a form and its initial draft version."""

    try:
        form = Form(
            title=form_data.title.strip(),
            description=form_data.description,
            status="draft",
            created_by=user_id,
        )

        db.add(form)
        db.flush()

        draft_version = FormVersion(
            form_id=form.id,
            version_number=1,
            is_active=True,
            published_at=None,
        )

        db.add(draft_version)
        db.commit()
        db.refresh(form)

        return form

    except Exception:
        db.rollback()
        raise


def get_user_forms(db: Session, user_id: UUID) -> list[Form]:
    """Return forms belonging only to the authenticated user."""

    statement = (
        select(Form)
        .where(Form.created_by == user_id)
        .order_by(Form.updated_at.desc())
    )

    return list(db.scalars(statement).all())


def get_form_by_id(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> Form | None:
    """Retrieve a form only if it belongs to the user."""

    statement = select(Form).where(
        Form.id == form_id,
        Form.created_by == user_id,
    )

    return db.scalar(statement)


def update_form(
    db: Session,
    form_id: UUID,
    user_id: UUID,
    form_data,
) -> Form | None:
    """Update the metadata of an owned draft form."""

    form = get_form_by_id(db, form_id, user_id)

    if form is None:
        return None

    if form.status != "draft":
        raise ValueError("Only draft forms can be updated")

    update_data = form_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        if value is not None and isinstance(value, str):
            value = value.strip()

        setattr(form, key, value)

    try:
        db.commit()
        db.refresh(form)
        return form

    except Exception:
        db.rollback()
        raise


def archive_form(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> Form | None:
    """Archive an owned form."""

    form = get_form_by_id(db, form_id, user_id)

    if form is None:
        return None

    if form.status == "archived":
        raise ValueError("Form is already archived")

    try:
        form.status = "archived"

        for version in form.versions:
            version.is_active = False

        db.commit()
        db.refresh(form)

        return form

    except Exception:
        db.rollback()
        raise
