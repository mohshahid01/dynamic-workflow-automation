
"""add share links and response id

Revision ID: 7e41e03ee250
Revises: 1ddc2f6e52f4
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7e41e03ee250"
down_revision: Union[str, Sequence[str], None] = "1ddc2f6e52f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Apply schema changes."""

    # 1. Create share_links table
    op.create_table(
        "share_links",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("form_version_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["form_version_id"],
            ["form_versions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_share_links_form_version_id",
        "share_links",
        ["form_version_id"],
        unique=False,
    )

    op.create_index(
        "ix_share_links_slug",
        "share_links",
        ["slug"],
        unique=True,
    )

    # 2. Add an index allowing only one active version per form
    op.create_index(
        "uq_form_versions_one_active",
        "form_versions",
        ["form_id"],
        unique=True,
        postgresql_where=sa.text("is_active IS TRUE"),
    )

    # 3. Update response_values unique constraint
    op.drop_constraint(
        "uq_submission_field_response",
        "response_values",
        type_="unique",
    )

    op.create_unique_constraint(
        "uq_response_submission_field",
        "response_values",
        ["submission_id", "field_id"],
    )

    # 4. Allow completion_time_seconds to be NULL
    op.alter_column(
        "submissions",
        "completion_time_seconds",
        existing_type=sa.Integer(),
        nullable=True,
    )

    # 5. Rename the existing primary-key column.
    # PostgreSQL preserves the primary key and automatically updates
    # the existing foreign key in response_values.
    op.alter_column(
        "submissions",
        "id",
        new_column_name="response_id",
        existing_type=sa.Uuid(),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Reverse schema changes."""

    # 1. Restore the original primary-key column name
    op.alter_column(
        "submissions",
        "response_id",
        new_column_name="id",
        existing_type=sa.Uuid(),
        existing_nullable=False,
    )

    # 2. Restore the original NOT NULL requirement
    op.alter_column(
        "submissions",
        "completion_time_seconds",
        existing_type=sa.Integer(),
        nullable=False,
    )

    # 3. Restore the original unique constraint
    op.drop_constraint(
        "uq_response_submission_field",
        "response_values",
        type_="unique",
    )

    op.create_unique_constraint(
        "uq_submission_field_response",
        "response_values",
        ["submission_id", "field_id"],
    )

    # 4. Remove the one-active-version index
    op.drop_index(
        "uq_form_versions_one_active",
        table_name="form_versions",
        postgresql_where=sa.text("is_active IS TRUE"),
    )

    # 5. Remove share_links indexes and table
    op.drop_index(
        "ix_share_links_slug",
        table_name="share_links",
    )

    op.drop_index(
        "ix_share_links_form_version_id",
        table_name="share_links",
    )

    op.drop_table("share_links")
