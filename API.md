<p align="left">
  <a href="README.md">📖 Overview</a> &nbsp;|&nbsp;
  <a href="SETUP.md">⚙️ Setup Instructions</a> &nbsp;|&nbsp;
  <a href="ARCHITECTURE.md">🏗️ Architecture</a> &nbsp;|&nbsp;
  <b>🔌 API Reference</b>
</p>

---

# API Reference

The API is served by the FastAPI application. The interactive OpenAPI
documentation is available at `/docs` while the app is running.

| Method | Path | Request body | Response | Notes |
| --- | --- | --- | --- | --- |
| `GET` | `/` | — | `text/html` | Serves Conversation Lab (`app/static/index.html`); excluded from the OpenAPI schema. |
| `GET` | `/health` | — | Health message | Verifies the `app.state.http_client` dependency. Currently returns status code `201`. |
| `POST` | `/conversations` | `{"title": string \| null}` | `ConversationResponseModel` | Defaults `title` to `"NewConversation"` when omitted or `null`. |
| `GET` | `/conversations/{conversation_id}/messages` | — | `ListMessagesResponseModel` | Messages are ordered by `id ASC`. Returns `404` if the conversation does not exist. |
| `POST` | `/conversations/{conversation_id}/messages` | `{"content": string}` (`min_length=1`) | `MessageResponseModel` | Sends conversation context to the LLM and persists the user and assistant messages with token usage. |

## Create a conversation

Send a `POST` request to `/conversations`:

```json
{
  "title": "My conversation"
}
```

The `title` may be `null`; when omitted or null, the service uses
`"NewConversation"`.

## Read conversation messages

Send a `GET` request to `/conversations/{conversation_id}/messages`. The
response contains that conversation's messages in ascending database ID order.
A missing conversation returns `404`.

## Send a message

Send a `POST` request to `/conversations/{conversation_id}/messages`:

```json
{
  "content": "Hello!"
}
```

The request content must contain at least one character. The service adds the
system prompt and selected conversation history before calling the LLM. On
success, it stores the user message and assistant response together with prompt
and completion token counts, then returns the assistant message.

The user and assistant messages are committed only after the LLM call succeeds.
A missing conversation returns `404`. An upstream LLM HTTP error is mapped to
`502`; other LLM exceptions are not currently mapped by the route.

## Health check

`GET /health` checks that the HTTP client dependency is available. The current
implementation returns status code `201`.
