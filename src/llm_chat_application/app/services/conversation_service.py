import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from llm_chat_application.app.clients.llm_client import llm_client
from llm_chat_application.app.models.conversations import Conversation
from llm_chat_application.app.models.messages import Message
from llm_chat_application.app.exceptions.conversation_exceptions import (
    ConversationNotFoundError,
)


async def create_conversation(title: str):
    print("hehe")


async def get_response(db: AsyncSession, id: int, http_client: httpx.AsyncClient):
    conversation = await db.get(Conversation, id)
    if conversation is None:
        raise ConversationNotFoundError
    messages_stmt = select(Message).where(Message.conversation_id == id)
    messages = await db.scalars(messages_stmt)
