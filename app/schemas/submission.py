from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.field import FieldResponse
from app.schemas.conditional_rule import ConditionalRuleResponse


class SubmissionCreate(BaseModel):
    answers: dict[UUID, Any]
    completion_time_seconds: int | None = Field(default=None, ge=0)


class PublicFormResponse(BaseModel):
    form_id: UUID
    title: str
    description: str | None
    version_number: int
    fields: list[FieldResponse]
    rules: list[ConditionalRuleResponse] = Field(default_factory=list)


class SubmissionResult(BaseModel):
    response_id: UUID
    submitted_at: datetime
    message: str = "Submission received successfully"


class AnswerResponse(BaseModel):
    field_id: UUID
    field_label: str
    value: Any


class SubmissionDetail(BaseModel):
    response_id: UUID
    form_version_id: UUID
    submitted_at: datetime
    completion_time_seconds: int | None
    answers: list[AnswerResponse]

    model_config = ConfigDict(from_attributes=True)
