
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Uuid,
    String,
    Boolean,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class ShareLink(Base):
    __tablename__ = "share_links"

    # Unique database ID
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # The published form version this link provides access to
    form_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("form_versions.id"),
        nullable=False,
        index=True,
    )

    # Random public URL identifier
    slug: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        nullable=False,
        index=True,
    )

    # Allows the owner to disable the link
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # Optional link expiration date
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Link creation date
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship with FormVersion
    form_version = relationship(
        "FormVersion",
        back_populates="share_links",
    )
