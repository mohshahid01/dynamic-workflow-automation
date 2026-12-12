import uuid

from sqlalchemy import (
    Uuid,
    String,
    Text,
    ForeignKey,
    CheckConstraint
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.database.connection import Base


class ConditionalRule(Base):

    __tablename__ = "conditional_rules"

    __table_args__ = (
        CheckConstraint(
            "operator IN ('equals', 'not_equals', 'contains', "
            "'greater_than', 'less_than', 'is_empty')",
            name="check_conditional_operator"
        ),
        CheckConstraint(
            "action IN ('show', 'hide', 'enable', 'disable', 'require')",
            name="check_conditional_action"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    trigger_field_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fields.id"),
        nullable=False,
        index=True
    )

    operator: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    comparison_value: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    target_field_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fields.id"),
        nullable=False,
        index=True
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    # Field that triggers the condition
    trigger_field = relationship(
        "Field",
        foreign_keys=[trigger_field_id]
    )

    # Field affected by the condition
    target_field = relationship(
        "Field",
        foreign_keys=[target_field_id]
    )
