from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse

from llm_chat_application.app.core.lifescycle import lifecycle
from llm_chat_application.app.dependencies.http import get_http_client
from llm_chat_application.app.api.routes.conversations import conversation_router

app = FastAPI(lifespan=lifecycle)

FRONTEND_PATH = Path(__file__).parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
async def frontend():
    return FileResponse(FRONTEND_PATH)


@app.get("/health", status_code=201)
async def healthcheck(http_client=Depends(get_http_client)):  # noqa: B008
    if http_client is None:
        return {"HTTP Client not found"}
    return {"HTTP Client Active, fastapi now running"}


app.include_router(conversation_router)
