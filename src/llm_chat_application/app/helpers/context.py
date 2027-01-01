from llm_chat_application.app.core.config import settings
from llm_chat_application.app.helpers.prompts import DEFAULT_SYSTEM_PROMPT
from llm_chat_application.app.schemas.llm import LlmMessage


def count_message_tokens(role: str, content: str) -> int:
    return (len(role) + len(content)) // 4 + 4


class ContextBudgetExceededError(Exception):
    pass


def context_builder(
    message_list: list[LlmMessage], current_message: str
) -> list[LlmMessage]:
    max_content_tokens = settings.max_tokens_model - 1000
    system_tokens = count_message_tokens(
        DEFAULT_SYSTEM_PROMPT.role, DEFAULT_SYSTEM_PROMPT.content
    )
    current_message_token = count_message_tokens("user", current_message)
    reserved_output_tokens = settings.max_tokens
    history_budget = (
        max_content_tokens
        - system_tokens
        - current_message_token
        - reserved_output_tokens
    )

    context: list[LlmMessage] = []
    if history_budget < 0:
        raise ContextBudgetExceededError
    for message in reversed(message_list):
        tokens = count_message_tokens(message.role, message.content)
        if tokens > history_budget:
            break
        context.append(message)
        history_budget = history_budget - tokens

    context.reverse()
    if context and context[0].role == "assistant":
        context.pop(0)
    context.insert(0, DEFAULT_SYSTEM_PROMPT)
    context.append(LlmMessage(role="user", content=current_message))
    return context
