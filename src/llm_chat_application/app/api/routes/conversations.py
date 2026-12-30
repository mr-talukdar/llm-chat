import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from llm_chat_application.app.dependencies.http import get_http_client
from llm_chat_application.app.db.sessions import get_db
from llm_chat_application.app.exceptions import llm_exceptions
from llm_chat_application.app.exceptions.conversation_exceptions import (
    ConversationNotFoundError,
)

from llm_chat_application.app.schemas.conversation import (
    ListMessagesResponseModel,
    ConversationResponseModel,
    CreateConversationRequestModel,
    MessageResponseModel,
    SendMessageRequestModel,
)
from llm_chat_application.app.services.conversation_service import (
    create_conversation,
    list_messages,
    send_message,
)

conversation_router = APIRouter()


@conversation_router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ListMessagesResponseModel,
)
async def get_conversation_messages(
    conversation_id: int, db: AsyncSession = Depends(get_db)
):
    try:
        return await list_messages(conversation_id, db)
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc


@conversation_router.post("/conversations", response_model=ConversationResponseModel)
async def create_llm_conversation(
    request: CreateConversationRequestModel, db: AsyncSession = Depends(get_db)
):
    if request.title is None:
        request.title = "NewConversation"
    title = request.title

    new_conversation = await create_conversation(title, db)
    return new_conversation


@conversation_router.post(
    "/conversations/{conversation_id}/messages", response_model=MessageResponseModel
)
async def send_llm_message(
    conversation_id: int,
    req: SendMessageRequestModel,
    http_client: httpx.AsyncClient = Depends(get_http_client),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await send_message(
            conversation_id=conversation_id,
            content=req.content,
            http_client=http_client,
            db=db,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc
    except llm_exceptions.LLMHttpError as exc:
        raise HTTPException(
            status_code=502, detail="The LLM service is not reachable"
        ) from exc
