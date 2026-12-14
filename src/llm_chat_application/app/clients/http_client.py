import httpx

from llm_chat_application.app.core.config import settings


def create_http_client(limits: httpx.Limits, timeout: int) -> httpx.AsyncClient:
    client = httpx.AsyncClient(
        base_url=settings.base_url, limits=limits, timeout=timeout
    )
    return client
