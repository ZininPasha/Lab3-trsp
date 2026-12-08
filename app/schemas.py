from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TEMPLATES = {"default", "minimal", "detailed"}
LIFELINE_KINDS = {"actor", "participant", "boundary", "control", "entity", "database"}
MESSAGE_KINDS = {"sync", "async", "return"}


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    owner: str = Field(default="student", max_length=120)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Имя проекта не может состоять из пробелов")
        return value.strip()


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    owner: str | None = Field(default=None, max_length=120)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Имя проекта не может состоять из пробелов")
        return value.strip() if value is not None else value


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    owner: str
    created_at: datetime


class DiagramCreate(BaseModel):
    project_id: int
    title: str = Field(min_length=1, max_length=200)
    template: str = Field(default="default", max_length=40)

    @field_validator("template")
    @classmethod
    def known_template(cls, value: str) -> str:
        if value not in TEMPLATES:
            raise ValueError(f"Неизвестный шаблон: {value}")
        return value


class DiagramUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    template: str | None = Field(default=None, max_length=40)

    @field_validator("template")
    @classmethod
    def known_template(cls, value: str | None) -> str | None:
        if value is not None and value not in TEMPLATES:
            raise ValueError(f"Неизвестный шаблон: {value}")
        return value


class DiagramOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    template: str
    sequence_no: int
    is_valid: bool


class LifelineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = Field(default="participant", max_length=30)
    position: int = Field(default=0, ge=0)
    color: str | None = Field(default=None, max_length=20)

    @field_validator("kind")
    @classmethod
    def known_kind(cls, value: str) -> str:
        if value not in LIFELINE_KINDS:
            raise ValueError(f"Неизвестный тип участника: {value}")
        return value


class LifelineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    diagram_id: int
    name: str
    kind: str
    position: int
    color: str | None


class MessageCreate(BaseModel):
    source_lifeline_id: int
    target_lifeline_id: int
    seq: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=500)
    kind: str = Field(default="sync", max_length=20)
    condition: str | None = Field(default=None, max_length=200)

    @field_validator("kind")
    @classmethod
    def known_kind(cls, value: str) -> str:
        if value not in MESSAGE_KINDS:
            raise ValueError(f"Неизвестный тип сообщения: {value}")
        return value


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    diagram_id: int
    source_lifeline_id: int
    target_lifeline_id: int
    seq: int
    text: str
    kind: str
    condition: str | None


class ValidationIssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    severity: str
    message: str
    hint: str | None


class ValidationRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    diagram_id: int
    is_valid: bool
    issue_count: int
    duration_ms: int
    created_at: datetime
    issues: list[ValidationIssueOut] = Field(default_factory=list)


class ExportRequest(BaseModel):
    fmt: Literal["puml", "png", "svg"]


class ExportOut(BaseModel):
    fmt: str
    filename: str
    size_bytes: int
    content: str
