from uuid import UUID
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


RuleOperator = Literal[
    "equals",
    "not_equals",
    "contains",
    "greater_than",
    "less_than",
    "is_empty",
]

RuleAction = Literal[
    "show",
    "hide",
    "enable",
    "disable",
    "require",
]


class ConditionalRuleCreate(BaseModel):
    trigger_field_id: UUID
    operator: RuleOperator
    comparison_value: str = Field(default="", max_length=1000)
    target_field_id: UUID
    action: RuleAction

    @model_validator(mode="after")
    def validate_fields(self):
        if self.trigger_field_id == self.target_field_id:
            raise ValueError("Trigger and target fields must be different")

        if self.operator != "is_empty" and not self.comparison_value.strip():
            raise ValueError("comparison_value cannot be empty for this operator")

        if self.operator in {"greater_than", "less_than"}:
            try:
                float(self.comparison_value)
            except ValueError:
                raise ValueError(
                    "greater_than and less_than require a numeric comparison value"
                )

        return self


class ConditionalRuleResponse(BaseModel):
    id: UUID
    trigger_field_id: UUID
    operator: RuleOperator
    comparison_value: str
    target_field_id: UUID
    action: RuleAction

    model_config = ConfigDict(from_attributes=True)
