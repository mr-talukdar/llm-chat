from sqlalchemy.ext.asyncio import create_async_engine

from llm_chat_application.app.core.config import settings

db_url = settings.database_url
db_engine = create_async_engine(db_url, pool_size=5, max_overflow=5, pool_pre_ping=True)
