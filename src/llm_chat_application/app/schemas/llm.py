from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LlmMessage(BaseModel):
    role: Literal["system", "developer", "assistant", "user"]
    content: str = Field(min_length=1)


class ChatOptions(BaseModel):
    num_ctx: int


class ChatCompletionRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    model: str
    messages: list[LlmMessage]
    options: ChatOptions
    temperature: float
    max_tokens: int


class LlmResponseChoice(BaseModel):
    index: int
    message: LlmMessage
    finish_reason: str


class UsageModel(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionResponse(BaseModel):
    _id: str
    _object: str
    _created_at: int
    model: str
    choices: list[LlmResponseChoice] = Field(min_length=1)
    usage: UsageModel
