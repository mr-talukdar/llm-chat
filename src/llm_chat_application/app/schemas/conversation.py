from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CreateConversationRequestModel(BaseModel):
    title: str | None = None
    model_config = ConfigDict(from_attributes=True)


class GetConversationRequestModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SendMessageRequestModel(BaseModel):
    content: str = Field(min_length=1)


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

    model_config = ConfigDict(from_attributes=True, extra="ignore")


class ListMessagesResponseModel(BaseModel):
    messages: list[MessageResponseModel]
