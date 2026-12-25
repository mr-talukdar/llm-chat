import httpx
import pytest

from llm_chat_application.app.clients import http_client


@pytest.mark.asyncio
async def test_create_http_client(monkeypatch):
    class TestSettings:
        base_url = "https://api.example.com/v1"

    monkeypatch.setattr(http_client, "settings", TestSettings())

    limits = httpx.Limits(
        max_connections=10,
        max_keepalive_connections=5,
    )

    client = http_client.create_http_client(limits, timeout=30)

    try:
        assert isinstance(client, httpx.AsyncClient)
        assert str(client.base_url) == "https://api.example.com/v1/"
        assert client.timeout == httpx.Timeout(30)
    finally:
        await client.aclose()
