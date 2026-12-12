"""extend conditional rule operators and actions"""

from typing import Sequence, Union

from alembic import op


revision: str = "c12d20261212"
down_revision: Union[str, Sequence[str], None] = "7e41e03ee250"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "check_conditional_operator",
        "conditional_rules",
        type_="check",
    )
    op.create_check_constraint(
        "check_conditional_operator",
        "conditional_rules",
        "operator IN ('equals', 'not_equals', 'contains', "
        "'greater_than', 'less_than', 'is_empty')",
    )

    op.drop_constraint(
        "check_conditional_action",
        "conditional_rules",
        type_="check",
    )
    op.create_check_constraint(
        "check_conditional_action",
        "conditional_rules",
        "action IN ('show', 'hide', 'enable', 'disable', 'require')",
    )


def downgrade() -> None:
    op.execute(
        "DELETE FROM conditional_rules "
        "WHERE operator = 'is_empty' OR action = 'require'"
    )

    op.drop_constraint(
        "check_conditional_operator",
        "conditional_rules",
        type_="check",
    )
    op.create_check_constraint(
        "check_conditional_operator",
        "conditional_rules",
        "operator IN ('equals', 'not_equals', 'contains', "
        "'greater_than', 'less_than')",
    )

    op.drop_constraint(
        "check_conditional_action",
        "conditional_rules",
        type_="check",
    )
    op.create_check_constraint(
        "check_conditional_action",
        "conditional_rules",
        "action IN ('show', 'hide', 'enable', 'disable')",
    )
