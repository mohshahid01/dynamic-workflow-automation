import uuid

from sqlalchemy import (
    Uuid,
    String,
    Integer,
    ForeignKey
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.database.connection import Base


class FieldOption(Base):

    __tablename__ = "field_options"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    field_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fields.id"),
        nullable=False,
        index=True
    )

    option_label: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    option_value: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    # Relationship with Field
    field = relationship(
        "Field",
        back_populates="options"
    )
