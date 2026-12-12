
from datetime import date
from math import isfinite
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


FieldType = Literal[
    "text",
    "textarea",
    "email",
    "number",
    "date",
    "select",
    "radio",
    "checkbox",
    "url",
    "phone",
]


class FieldOptionCreate(BaseModel):
    option_label: str = Field(min_length=1, max_length=255)
    option_value: str = Field(min_length=1, max_length=255)


class FieldCreate(BaseModel):
    label: str = Field(min_length=1, max_length=255)
    field_type: FieldType
    placeholder: str | None = Field(default=None, max_length=255)
    is_required: bool = False
    validation_config: dict | None = None
    options: list[FieldOptionCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_field_configuration(self):
        choice_types = {"select", "radio", "checkbox"}

        # Validate field options.
        if self.field_type in choice_types and not self.options:
            raise ValueError(
                "Select, radio, and checkbox fields require options"
            )

        if self.field_type not in choice_types and self.options:
            raise ValueError(
                "Options are only allowed for select, radio, and checkbox fields"
            )

        values = [option.option_value for option in self.options]

        if len(values) != len(set(values)):
            raise ValueError("Option values must be unique")

        # No validation configuration supplied.
        config = self.validation_config

        if config is None:
            return self

        # Allowed validation keys for each field type.
        allowed_keys = {
            "text": {"min_length", "max_length"},
            "textarea": {"min_length", "max_length"},
            "email": {"min_length", "max_length"},
            "url": {"min_length", "max_length"},
            "phone": {"min_length", "max_length"},
            "number": {"minimum", "maximum"},
            "date": {"minimum", "maximum"},
            "checkbox": {"min_selections", "max_selections"},
            "select": set(),
            "radio": set(),
        }

        allowed = allowed_keys[self.field_type]

        unsupported = set(config.keys()) - allowed

        if unsupported:
            raise ValueError(
                f"Unsupported validation settings for {self.field_type}: "
                f"{', '.join(sorted(unsupported))}"
            )

        # Validate string length settings.
        if self.field_type in {
            "text", "textarea", "email", "url", "phone"
        }:
            for key in ("min_length", "max_length"):
                value = config.get(key)

                if value is not None:
                    if isinstance(value, bool) or not isinstance(value, int):
                        raise ValueError(f"{key} must be an integer")

                    if value < 0:
                        raise ValueError(f"{key} cannot be negative")

            minimum = config.get("min_length")
            maximum = config.get("max_length")

            if minimum is not None and maximum is not None:
                if minimum > maximum:
                    raise ValueError(
                        "min_length cannot exceed max_length"
                    )

        # Validate numeric boundaries.
        if self.field_type == "number":
            for key in ("minimum", "maximum"):
                value = config.get(key)

                if value is not None:
                    if isinstance(value, bool) or not isinstance(
                        value, (int, float)
                    ):
                        raise ValueError(f"{key} must be a number")

                    if not isfinite(value):
                        raise ValueError(f"{key} must be finite")

            minimum = config.get("minimum")
            maximum = config.get("maximum")

            if minimum is not None and maximum is not None:
                if minimum > maximum:
                    raise ValueError(
                        "minimum cannot exceed maximum"
                    )

        # Validate date boundaries.
        if self.field_type == "date":
            parsed_dates = {}

            for key in ("minimum", "maximum"):
                value = config.get(key)

                if value is not None:
                    if not isinstance(value, str):
                        raise ValueError(
                            f"Date {key} must be an ISO date string"
                        )

                    try:
                        parsed_dates[key] = date.fromisoformat(value)
                    except ValueError:
                        raise ValueError(
                            f"Date {key} must use YYYY-MM-DD format"
                        )

            minimum = parsed_dates.get("minimum")
            maximum = parsed_dates.get("maximum")

            if minimum is not None and maximum is not None:
                if minimum > maximum:
                    raise ValueError(
                        "Date minimum cannot be after maximum"
                    )

        # Validate checkbox selection limits.
        if self.field_type == "checkbox":
            for key in ("min_selections", "max_selections"):
                value = config.get(key)

                if value is not None:
                    if isinstance(value, bool) or not isinstance(value, int):
                        raise ValueError(f"{key} must be an integer")

                    if value < 0:
                        raise ValueError(f"{key} cannot be negative")

                    if value > len(self.options):
                        raise ValueError(
                            f"{key} cannot exceed the number of options"
                        )

            minimum = config.get("min_selections")
            maximum = config.get("max_selections")

            if minimum is not None and maximum is not None:
                if minimum > maximum:
                    raise ValueError(
                        "min_selections cannot exceed max_selections"
                    )

        return self


class FieldOptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    option_label: str
    option_value: str
    display_order: int


class FieldResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    form_version_id: UUID
    label: str
    field_type: str
    placeholder: str | None
    is_required: bool
    display_order: int
    validation_config: dict | None
    options: list[FieldOptionResponse] = Field(default_factory=list)


class ReorderFieldsRequest(BaseModel):
    field_ids: list[UUID] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_ids(self):
        if len(self.field_ids) != len(set(self.field_ids)):
            raise ValueError("Duplicate field IDs are not allowed")

        return self
