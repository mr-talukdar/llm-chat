from sqlalchemy_async_session_factory import create_async_session_maker

from llm_chat_application.app.db.engine import db_engine

localSession = create_async_session_maker(db_engine, expire_on_commit=False)


async def get_db():
    db = localSession()
    try:
        yield db
    finally:
        await db.aclose()
