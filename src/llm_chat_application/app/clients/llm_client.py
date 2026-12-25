import httpx
from pydantic import ValidationError

from llm_chat_application.app.core.config import settings
from llm_chat_application.app.exceptions import llm_exceptions
from llm_chat_application.app.schemas.llm import (
    ChatCompletionRequest,
    ChatCompletionResponse,
)


async def llm_client(
    request: ChatCompletionRequest,
    http_Client: httpx.AsyncClient,
) -> ChatCompletionResponse:
    try:
        llm_response = await http_Client.post(
            url=f"{settings.base_url}/chat/completions",
            json=request.model_dump(mode="json"),
            headers={"Authorization": f"Bearer {settings.api_key.get_secret_value()}"},
        )
        llm_response.raise_for_status()
        chat_result = ChatCompletionResponse.model_validate(llm_response.json())
        chat_choice = chat_result.choices[0]
        if chat_choice.finish_reason == "length":
            raise llm_exceptions.LLMTruncationError
        if chat_choice.finish_reason == "content_filter":
            raise llm_exceptions.LLMContentFilterError
        if chat_choice.finish_reason != "stop":
            raise llm_exceptions.LLMException
        return chat_result
    except httpx.HTTPStatusError as exc:
        raise llm_exceptions.LLMHttpError(exc.response.status_code, exc.response.text)
    except ValidationError as exc:
        raise llm_exceptions.LLMException from exc
