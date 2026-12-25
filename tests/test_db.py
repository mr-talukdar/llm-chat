import pytest
from sqlalchemy.orm import DeclarativeBase

from llm_chat_application.app.db import engine as engine_module
from llm_chat_application.app.db import sessions
from llm_chat_application.app.db.base import Base


def test_base_is_declarative():
    assert issubclass(Base, DeclarativeBase)


@pytest.mark.asyncio
async def test_get_db_yields_session_and_closes_it(monkeypatch):
    class FakeSession:
        def __init__(self):
            self.closed = False

        async def aclose(self):
            self.closed = True

    session = FakeSession()
    monkeypatch.setattr(sessions, "localSession", lambda: session)

    generator = sessions.get_db()
    yielded_session = await anext(generator)

    assert yielded_session is session

    await generator.aclose()
    assert session.closed


def test_database_engine_configuration(monkeypatch):
    calls = {}

    def fake_create_async_engine(url, **kwargs):
        calls["url"] = url
        calls["kwargs"] = kwargs
        return object()

    import sqlalchemy.ext.asyncio

    monkeypatch.setattr(
        sqlalchemy.ext.asyncio,
        "create_async_engine",
        fake_create_async_engine,
    )
    monkeypatch.setattr(
        engine_module.settings,
        "database_url",
        "postgresql+asyncpg://test:test@localhost/test",
    )

    import importlib

    reloaded_engine = importlib.reload(engine_module)

    assert calls["url"] == "postgresql+asyncpg://test:test@localhost/test"
    assert calls["kwargs"] == {
        "pool_size": 5,
        "max_overflow": 5,
        "pool_pre_ping": True,
    }
    assert reloaded_engine.db_engine is not None
