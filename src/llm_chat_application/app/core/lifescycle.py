from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from llm_chat_application.app.clients.http_client import create_http_client
from llm_chat_application.app.db.engine import db_engine


@asynccontextmanager
async def lifecycle(app: FastAPI):
    try:
        limits = httpx.Limits(max_connections=50, max_keepalive_connections=20)
        async with create_http_client(limits, timeout=50) as client:
            app.state.http_client = client
            yield
    finally:
        await db_engine.dispose()
