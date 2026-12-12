
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FormCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class FormUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class FormResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    status: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime


class FormVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    form_id: UUID
    version_number: int
    is_active: bool
    published_at: datetime | None
