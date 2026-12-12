import uuid

from sqlalchemy import (
    Uuid,
    String,
    Boolean,
    Integer,
    ForeignKey
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.database.connection import Base


class Field(Base):

    __tablename__ = "fields"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    form_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("form_versions.id"),
        nullable=False,
        index=True
    )

    label: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    field_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    placeholder: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    is_required: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    validation_config: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    # Relationship with FormVersion
    form_version = relationship(
        "FormVersion",
        back_populates="fields"
    )
    
    response_values = relationship(
    "ResponseValue",
    back_populates="field",
    )
    # Relationship with FieldOption
    options = relationship(
        "FieldOption",
        back_populates="field"
    )
