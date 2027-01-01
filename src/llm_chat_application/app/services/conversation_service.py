from datetime import UTC, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from llm_chat_application.app.clients.llm_client import llm_client
from llm_chat_application.app.core.config import settings
from llm_chat_application.app.exceptions.conversation_exceptions import (
    ConversationNotFoundError,
)
from llm_chat_application.app.helpers.context import context_builder
from llm_chat_application.app.models.conversations import Conversation
from llm_chat_application.app.models.messages import Message
from llm_chat_application.app.schemas.conversation import (
    ConversationResponseModel,
    ListMessagesResponseModel,
    MessageResponseModel,
)
from llm_chat_application.app.schemas.llm import (
    ChatCompletionRequest,
    ChatOptions,
    LlmMessage,
)


async def get_conversation(conversation_id: int, db: AsyncSession) -> Conversation:
    convo_stmt = select(Conversation).where(Conversation.id == conversation_id)
    conversation = await db.scalar(convo_stmt)
    if conversation is None:
        raise ConversationNotFoundError
    return conversation


async def create_conversation(
    title: str, db: AsyncSession
) -> ConversationResponseModel:
    new_conversation = Conversation(title=title)
    db.add(new_conversation)
    await db.commit()
    return ConversationResponseModel.model_validate(new_conversation)


async def list_messages(
    conversation_id: int, db: AsyncSession
) -> ListMessagesResponseModel:
    await get_conversation(conversation_id, db)
    messages_stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
    )
    db_messages = await db.scalars(messages_stmt)
    return ListMessagesResponseModel.model_validate(
        {"messages": list(db_messages.all())}
    )


async def send_message(
    conversation_id: int,
    content: str,
    http_client: httpx.AsyncClient,
    db: AsyncSession,
) -> MessageResponseModel:
    conversation = await get_conversation(conversation_id, db)
    messages_stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
    )
    db_messages = await db.scalars(messages_stmt)
    llm_messages = [
        LlmMessage.model_validate({"role": message.role, "content": message.content})
        for message in db_messages.all()
    ]

    llm_context = context_builder(llm_messages, content)

    llm_request = ChatCompletionRequest(
        model=settings.model,
        messages=llm_context,
        options=ChatOptions(num_ctx=8192),
        temperature=0.9,
        max_tokens=settings.max_tokens,
    )
    llm_response = await llm_client(llm_request, http_client)
    assistant_message = llm_response.choices[0].message

    user_record = Message(
        conversation_id=conversation_id,
        role="user",
        content=content,
        prompt_tokens=llm_response.usage.prompt_tokens,
    )
    assistant_record = Message(
        conversation_id=conversation_id,
        role=assistant_message.role,
        content=assistant_message.content,
        completion_tokens=llm_response.usage.completion_tokens,
    )
    conversation.updated_at = datetime.now(UTC)
    db.add_all([user_record, assistant_record])
    await db.flush()
    response = MessageResponseModel.model_validate(assistant_record)
    await db.commit()
    return response
