import json

import httpx
import pytest
from pydantic import SecretStr

from llm_chat_application.app.clients import llm_client as llm_client_module
from llm_chat_application.app.exceptions import llm_exceptions
from llm_chat_application.app.schemas.llm import (
    ChatCompletionRequest,
    LlmMessage,
)


@pytest.fixture
def llm_request():
    return ChatCompletionRequest(
        model="test-model",
        messages=[LlmMessage(role="user", content="Hello")],
        temperature=0.7,
        max_tokens=100,
    )


@pytest.fixture(autouse=True)
def test_settings(monkeypatch):
    class TestSettings:
        base_url = "https://api.example.com/v1"
        api_key = SecretStr("test-api-key")

    monkeypatch.setattr(llm_client_module, "settings", TestSettings())


def success_payload(finish_reason="stop"):
    return {
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "created": 123,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": "Hello"},
                "finish_reason": finish_reason,
            }
        ],
        "usage": {
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "total_tokens": 2,
        },
    }


@pytest.mark.asyncio
async def test_successful_response_sends_request(llm_request):
    captured = {}

    async def handler(request):
        captured["url"] = str(request.url)
        captured["json"] = request.content
        captured["authorization"] = request.headers["Authorization"]
        return httpx.Response(
            200,
            json=success_payload(),
            request=request,
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://api.example.com/v1",
    ) as client:
        result = await llm_client_module.llm_client(llm_request, client)

    assert result.model == "test-model"
    assert result.choices[0].finish_reason == "stop"
    assert captured["url"] == "https://api.example.com/v1/chat/completions"
    assert json.loads(captured["json"])["model"] == "test-model"
    assert captured["authorization"] == "Bearer test-api-key"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("finish_reason", "exception_type"),
    [
        ("length", llm_exceptions.LLMTruncationError),
        ("content_filter", llm_exceptions.LLMContentFilterError),
        ("tool_calls", llm_exceptions.LLMException),
    ],
)
async def test_non_success_finish_reasons(
    llm_request,
    finish_reason,
    exception_type,
):
    async def handler(request):
        return httpx.Response(
            200,
            json=success_payload(finish_reason),
            request=request,
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://api.example.com/v1",
    ) as client:
        with pytest.raises(exception_type):
            await llm_client_module.llm_client(llm_request, client)


@pytest.mark.asyncio
async def test_http_error(llm_request):
    async def handler(request):
        return httpx.Response(
            429,
            text='{"error":"rate limited"}',
            request=request,
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://api.example.com/v1",
    ) as client:
        with pytest.raises(llm_exceptions.LLMHttpError) as exc_info:
            await llm_client_module.llm_client(llm_request, client)

    assert exc_info.value.status_code == 429
    assert "rate limited" in str(exc_info.value)


@pytest.mark.asyncio
async def test_invalid_response_schema(llm_request):
    async def handler(request):
        return httpx.Response(
            200,
            json={
                "choices": [],
                "usage": {},
            },
            request=request,
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="https://api.example.com/v1",
    ) as client:
        with pytest.raises(llm_exceptions.LLMException):
            await llm_client_module.llm_client(llm_request, client)
