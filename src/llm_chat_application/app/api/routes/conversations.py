from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from llm_chat_application.app.db.sessions import get_db
from llm_chat_application.app.exceptions import llm_exceptions
from llm_chat_application.app.exceptions.conversation_exceptions import (
    ConversationNotFoundError,
)

from llm_chat_application.app.models.conversations import Conversation

conversation_router = APIRouter()


@conversation_router.post("/conversations/{id}/messages")
async def conversation_route(id: int, db: AsyncSession = Depends(get_db)):
    try:
        exists = await db.get(Conversation, id)
    except ConversationNotFoundError:
        raise HTTPException(404, "Conversation not found")
    except llm_exceptions.LLMHttpError as exc:
        raise HTTPException(502, "The llm service isnt reachable") from exc
