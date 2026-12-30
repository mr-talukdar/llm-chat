import httpx
import pytest

from llm_chat_application.app.main import app


@pytest.mark.asyncio
async def test_frontend_is_served_from_root():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        response = await client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Conversation Lab" in response.text
    assert "/conversations" in response.text
