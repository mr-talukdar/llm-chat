from fastapi import Depends, FastAPI

from llm_chat_application.app.core.lifescycle import lifecycle
from llm_chat_application.app.dependencies.http import get_http_client

app = FastAPI(lifespan=lifecycle)


@app.get("/health", status_code=201)
async def healthcheck(http_client=Depends(get_http_client)):  # noqa: B008
    if http_client is not None:
        return {"HTTP Client not found"}
    return {"HTTP Client Active, fastapi now running"}
