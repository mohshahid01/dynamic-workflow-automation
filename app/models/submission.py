
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Uuid,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Submission(Base):
    __tablename__ = "submissions"

    __table_args__ = (
        CheckConstraint(
            "completion_time_seconds IS NULL OR completion_time_seconds >= 0",
            name="ck_submission_completion_time",
        ),
    )

    # Unique ID for each submitted form response
    response_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Identifies which published form version was submitted
    form_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("form_versions.id"),
        nullable=False,
        index=True,
    )

    # Date and time when the form was submitted
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Time taken by the user to complete the form
    completion_time_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    # Relationship with FormVersion
    form_version = relationship(
        "FormVersion",
        back_populates="submissions",
    )

    # Relationship with ResponseValue
    response_values = relationship(
        "ResponseValue",
        back_populates="submission",
        cascade="all, delete-orphan",
    )
