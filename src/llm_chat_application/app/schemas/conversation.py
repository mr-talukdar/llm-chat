from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict

from llm_chat_application.app.schemas.llm import LlmMessage


class CreateConversationRequestModel(BaseModel):
    title: str | None = None


class SendMessageRequestModel(BaseModel):
    content: str


class ConversationResponseModel(BaseModel):
    id: int
    title: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageResponseModel(BaseModel):
    id: int
    conversation_id: int
    role: Literal["system", "developer", "assistant", "user"]
    content: str
    created_at: datetime


class ListMessagesModel(BaseModel):
    conversation_id: int
    messages: list[LlmMessage]
