from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from llm_chat_application.app.exceptions.conversation_exceptions import (
    ConversationNotFoundError,
)
from llm_chat_application.app.models.conversations import Conversation
from llm_chat_application.app.models.messages import Message
from llm_chat_application.app.schemas.llm import LlmMessage
from llm_chat_application.app.services import conversation_service


class ScalarResults:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, conversation):
        self.conversation = conversation
        self.messages = []
        self.pending = []
        self.commit_count = 0
        self.next_id = 1

    async def scalar(self, _statement):
        return self.conversation

    async def scalars(self, _statement):
        return ScalarResults(sorted(self.messages, key=lambda message: message.id))

    def add(self, obj):
        self.pending.append(obj)

    def add_all(self, objects):
        self.pending.extend(objects)

    async def flush(self):
        for message in self.pending:
            message.id = self.next_id
            if getattr(message, "created_at", None) is None:
                message.created_at = datetime.now(UTC)
            if getattr(message, "updated_at", None) is None:
                message.updated_at = datetime.now(UTC)
            self.next_id += 1
            if isinstance(message, Message):
                self.messages.append(message)
        self.pending.clear()

    async def commit(self):
        await self.flush()
        self.commit_count += 1


@pytest.mark.asyncio
async def test_create_conversation_persists_and_returns_response():
    db = FakeSession(None)

    result = await conversation_service.create_conversation("Test", db)

    assert result.id == 1
    assert result.title == "Test"
    assert db.commit_count == 1


def make_llm_response(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=LlmMessage(role="assistant", content=content)
            )
        ],
        usage=SimpleNamespace(prompt_tokens=3, completion_tokens=2),
    )


@pytest.mark.asyncio
async def test_send_message_persists_pairs_and_reuses_ordered_history(monkeypatch):
    conversation = Conversation(
        id=1,
        title="Test",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db = FakeSession(conversation)
    requests = []

    async def fake_llm_client(request, _http_client):
        requests.append(request)
        return make_llm_response(f"answer {len(requests)}")

    monkeypatch.setattr(conversation_service, "llm_client", fake_llm_client)

    first_response = await conversation_service.send_message(
        1, "first question", AsyncMock(), db
    )
    second_response = await conversation_service.send_message(
        1, "second question", AsyncMock(), db
    )

    assert first_response.content == "answer 1"
    assert second_response.content == "answer 2"
    assert [message.content for message in requests[1].messages] == [
        "first question",
        "answer 1",
        "second question",
    ]
    assert [message.id for message in db.messages] == [1, 2, 3, 4]
    assert [message.role for message in db.messages] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert db.messages[0].prompt_tokens == 3
    assert db.messages[1].completion_tokens == 2
    assert db.commit_count == 2


@pytest.mark.asyncio
async def test_send_message_does_not_call_llm_for_missing_conversation(monkeypatch):
    db = FakeSession(None)
    llm_mock = AsyncMock()
    monkeypatch.setattr(conversation_service, "llm_client", llm_mock)

    with pytest.raises(ConversationNotFoundError):
        await conversation_service.send_message(99, "question", AsyncMock(), db)

    llm_mock.assert_not_awaited()
    assert db.messages == []
    assert db.commit_count == 0


@pytest.mark.asyncio
async def test_list_messages_returns_messages_in_id_order():
    conversation = Conversation(
        id=1,
        title="Test",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db = FakeSession(conversation)
    db.messages = [
        Message(
            id=2,
            conversation_id=1,
            role="assistant",
            content="reply",
            created_at=datetime.now(UTC),
        ),
        Message(
            id=1,
            conversation_id=1,
            role="user",
            content="question",
            created_at=datetime.now(UTC),
        ),
    ]

    result = await conversation_service.list_messages(1, db)

    assert [message.id for message in result.messages] == [1, 2]
