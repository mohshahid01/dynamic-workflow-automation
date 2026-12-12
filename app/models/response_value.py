
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Uuid,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class ResponseValue(Base):
    __tablename__ = "response_values"

    __table_args__ = (
        UniqueConstraint(
            "submission_id",
            "field_id",
            name="uq_response_submission_field",
        ),
    )

    # Unique ID for this individual answer
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Connects this answer to a form submission
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("submissions.response_id"),
        nullable=False,
        index=True,
    )

    # Identifies the form field being answered
    field_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fields.id"),
        nullable=False,
        index=True,
    )

    # Stores the actual answer; JSONB supports text, numbers,
    # booleans, arrays, and structured values
    value: Mapped[dict | list | str | int | float | bool | None] = (
        mapped_column(JSONB, nullable=True)
    )

    # Date and time when the answer record was created
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship with Submission
    submission = relationship(
        "Submission",
        back_populates="response_values",
    )

    # Relationship with Field
    field = relationship(
        "Field",
        back_populates="response_values",
    )
