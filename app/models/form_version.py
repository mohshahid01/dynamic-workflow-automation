
import uuid
from datetime import datetime

from sqlalchemy import (
    Uuid,
    Boolean,
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class FormVersion(Base):
    __tablename__ = "form_versions"

    __table_args__ = (
        UniqueConstraint(
            "form_id",
            "version_number",
            name="uq_form_version_number",
        ),
        CheckConstraint(
            "version_number > 0",
            name="ck_form_version_positive",
        ),
        Index(
            "uq_form_versions_one_active",
            "form_id",
            unique=True,
            postgresql_where=text("is_active IS TRUE"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("forms.id"),
        nullable=False,
        index=True,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationship with Form
    form = relationship(
        "Form",
        back_populates="versions",
    )

    # Relationship with Field
    fields = relationship(
        "Field",
        back_populates="form_version",
        cascade="all, delete-orphan",
    )

    # Relationship with Submission
    submissions = relationship(
        "Submission",
        back_populates="form_version",
    )

    # Relationship with ShareLink
    share_links = relationship(
        "ShareLink",
        back_populates="form_version",
    )
