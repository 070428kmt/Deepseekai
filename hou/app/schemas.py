from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    expires_at: datetime


class ModelOut(BaseModel):
    id: str
    name: str
    reasoning: bool


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    model: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    reasoning: str | None
    model: str | None
    status: str
    created_at: datetime


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    model: str
    content: str


class RegenerateRequest(BaseModel):
    model: str


class RenameRequest(BaseModel):
    title: str

    @field_validator("title")
    @classmethod
    def title_valid(cls, v: str) -> str:
        v = v.strip()
        if not 1 <= len(v) <= 255:
            raise ValueError("标题须为 1–255 个字符")
        return v