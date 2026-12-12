from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.form import Form
from app.models.form_version import FormVersion
from app.models.field import Field
from app.models.conditional_rule import ConditionalRule
from app.schemas.conditional_rule import ConditionalRuleCreate


def get_editable_version(
    db: Session,
    form_id: UUID,
    user_id: UUID,
) -> FormVersion:
    form = db.scalar(
        select(Form).where(
            Form.id == form_id,
            Form.created_by == user_id,
        )
    )

    if form is None:
        raise LookupError("Form not found")

    if form.status != "draft":
        raise ValueError("Conditional rules can only be managed in draft forms")

    version = db.scalar(
        select(FormVersion).where(
            FormVersion.form_id == form_id,
            FormVersion.is_active.is_(True),
            FormVersion.published_at.is_(None),
        )
    )

    if version is None:
        raise ValueError("No active editable draft version found")

    return version


def validate_rule_fields(
    db: Session,
    version_id: UUID,
    trigger_field_id: UUID,
    target_field_id: UUID,
) -> None:
    field_ids = set(
        db.scalars(
            select(Field.id).where(
                Field.form_version_id == version_id,
                Field.id.in_([trigger_field_id, target_field_id]),
            )
        ).all()
    )

    if trigger_field_id not in field_ids:
        raise ValueError("Trigger field does not belong to the active draft version")

    if target_field_id not in field_ids:
        raise ValueError("Target field does not belong to the active draft version")


def list_rules(
    db: Session,
    version_id: UUID,
) -> list[ConditionalRule]:
    return db.scalars(
        select(ConditionalRule)
        .join(
            Field,
            ConditionalRule.trigger_field_id == Field.id,
        )
        .where(Field.form_version_id == version_id)
        .order_by(ConditionalRule.id)
    ).all()


def create_rule(
    db: Session,
    version_id: UUID,
    data: ConditionalRuleCreate,
) -> ConditionalRule:
    validate_rule_fields(
        db,
        version_id,
        data.trigger_field_id,
        data.target_field_id,
    )

    rule = ConditionalRule(
        trigger_field_id=data.trigger_field_id,
        operator=data.operator,
        comparison_value=data.comparison_value,
        target_field_id=data.target_field_id,
        action=data.action,
    )

    db.add(rule)
    db.commit()
    db.refresh(rule)

    return rule


def get_rule(
    db: Session,
    version_id: UUID,
    rule_id: UUID,
) -> ConditionalRule | None:
    return db.scalar(
        select(ConditionalRule)
        .join(
            Field,
            ConditionalRule.trigger_field_id == Field.id,
        )
        .where(
            ConditionalRule.id == rule_id,
            Field.form_version_id == version_id,
        )
    )


def update_rule(
    db: Session,
    version_id: UUID,
    rule_id: UUID,
    data: ConditionalRuleCreate,
) -> ConditionalRule:
    rule = get_rule(db, version_id, rule_id)

    if rule is None:
        raise LookupError("Conditional rule not found")

    validate_rule_fields(
        db,
        version_id,
        data.trigger_field_id,
        data.target_field_id,
    )

    rule.trigger_field_id = data.trigger_field_id
    rule.operator = data.operator
    rule.comparison_value = data.comparison_value
    rule.target_field_id = data.target_field_id
    rule.action = data.action

    db.commit()
    db.refresh(rule)

    return rule


def delete_rule(
    db: Session,
    version_id: UUID,
    rule_id: UUID,
) -> None:
    rule = get_rule(db, version_id, rule_id)

    if rule is None:
        raise LookupError("Conditional rule not found")

    db.delete(rule)
    db.commit()
