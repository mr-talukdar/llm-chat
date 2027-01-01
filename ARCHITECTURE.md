<p align="left">
  <a href="README.md">📖 Overview</a> &nbsp;|&nbsp;
  <a href="SETUP.md">⚙️ Setup Instructions</a> &nbsp;|&nbsp;
  <b>🏗️ Architecture</b> &nbsp;|&nbsp;
  <a href="API.md">🔌 API Reference</a>
</p>

---

# Architecture

## High-level architecture

```mermaid
flowchart LR
    UI["Conversation Lab\n(static/index.html)"] -->|HTTP / JSON| API["FastAPI App\n(main.py)"]
    API --> Health["GET /health"]
    API --> Router["Conversation Router\n(api/routes/conversations.py)"]

    Router --> Service["Conversation Service\n(services/conversation_service.py)"]
    Router -->|Depends| DBDep["get_db\n(db/sessions.py)"]
    Router -->|Depends| HTTPDep["get_http_client\n(dependencies/http.py)"]

    Service --> Context["Context Builder\n(helpers/context.py)"]
    Context --> Prompt["System Prompt\n(helpers/prompts.py)"]
    Service --> Models["ORM Models\n(Conversation, Message)"]
    Service --> LLMClient["llm_client\n(clients/llm_client.py)"]

    Models --> Engine["Async Engine\n(db/engine.py)"]
    Engine --> PG[("PostgreSQL / Neon")]

    LLMClient --> HTTPClient["Shared httpx.AsyncClient\n(app.state.http_client)"]
    HTTPClient --> Provider["OpenAI-compatible API\n(e.g. Ollama)"]

    Lifespan["lifespan\n(core/lifescycle.py)"] -.->|creates / closes| HTTPClient
    Lifespan -.->|disposes on shutdown| Engine
```

## Resource lifecycle

1. **Startup (`core/lifescycle.py`):** Initializes a shared
   `httpx.AsyncClient` with `max_connections=50`,
   `max_keepalive_connections=20`, and a hardcoded `timeout=50`, then stores it
   on `app.state.http_client`.
2. **Per request:**
   - `get_http_client` returns `req.app.state.http_client`.
   - `get_db` yields an `AsyncSession` configured with
     `expire_on_commit=False`, using the pooled async engine
     (`pool_size=5`, `max_overflow=5`, `pool_pre_ping=True`), and closes it in a
     `finally` block.
3. **Shutdown:** Closes the `httpx.AsyncClient` and calls
   `await db_engine.dispose()`.

## Message send flow

The flow below describes `POST /conversations/{conversation_id}/messages`:

```mermaid
sequenceDiagram
    participant C as Client / UI
    participant R as conversations.py
    participant S as conversation_service.py
    participant DB as PostgreSQL
    participant L as llm_client.py
    participant P as LLM Provider

    C->>R: POST /conversations/{id}/messages {content}
    R->>S: send_message(id, content, http_client, db)
    S->>DB: SELECT conversation WHERE id = ?
    alt Conversation missing
        DB-->>S: None
        S-->>R: ConversationNotFoundError
        R-->>C: 404 Not Found
    end
    S->>DB: SELECT messages WHERE conversation_id = ? ORDER BY id ASC
    DB-->>S: prior messages
    S->>S: Build context (system prompt + selected history + current message)
    S->>L: llm_client(request, http_client)
    L->>P: POST /chat/completions
    alt Provider HTTP error
        P-->>L: 4xx / 5xx
        L-->>R: LLMHttpError
        R-->>C: 502 Bad Gateway
    end
    P-->>L: ChatCompletionResponse (choices, usage)
    L-->>S: Validated response (finish_reason == "stop")
    S->>DB: INSERT user & assistant messages (+ token counts), UPDATE updated_at
    S->>DB: COMMIT
    S-->>R: MessageResponseModel (assistant message)
    R-->>C: 200 OK
```

Messages are committed **after** the LLM call succeeds, preventing orphaned user
turns when the upstream provider fails.

## Context construction

`helpers/context.py` builds the messages sent to the LLM:

- It inserts the system prompt from `helpers/prompts.py` at the start of each
  request and appends the current user message.
- It selects recent conversation history while reserving budget for the system
  prompt, current message, and `MAX_TOKENS` response.
- `MAX_TOKENS_MODEL` is reduced by 1,000 tokens for overhead before computing
  the history budget.
- Token use is estimated as `(len(role) + len(content)) // 4 + 4`; it is an
  approximation, not a model tokenizer.
- If the oldest selected history message is an assistant message, it is
  removed so the selected history begins with a user message.
- If the current message and reserved tokens exceed the available budget,
  `ContextBudgetExceededError` is raised.

The request also includes an Ollama `num_ctx` option currently hardcoded to
`8192`. The system prompt itself is defined in
`src/llm_chat_application/app/helpers/prompts.py`.

## LLM client behavior

The LLM client sends a chat completion request to
`{BASE_URL}/chat/completions`, validates the response with Pydantic, and checks
the first choice's `finish_reason`:

- `stop` returns the response successfully.
- `length` raises `LLMTruncationError`.
- `content_filter` raises `LLMContentFilterError`.
- Any other finish reason raises the generic `LLMException`.

An HTTP error response raises `LLMHttpError`. Response validation failures are
also converted to `LLMException`.

## Database schema

Defined in `app/models/conversations.py` and `app/models/messages.py`, and
migrated via
`migrations/versions/e5548c7b6367_create_conversations_and_messages.py`:

```mermaid
erDiagram
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS {
        int id PK "autoincrement"
        varchar title "nullable"
        timestamptz created_at "default CURRENT_TIMESTAMP"
        timestamptz updated_at "default CURRENT_TIMESTAMP, onupdate"
    }
    MESSAGES {
        int id PK "autoincrement"
        int conversation_id FK "indexed, ON DELETE CASCADE"
        varchar role "system | developer | assistant | user"
        varchar content "not null"
        timestamptz created_at "default CURRENT_TIMESTAMP"
        int prompt_tokens "nullable (stored on user row)"
        int completion_tokens "nullable (stored on assistant row)"
    }
```

## Project structure

```text
.
├── alembic.ini
├── migrations/
│   ├── env.py
│   └── versions/
│       └── e5548c7b6367_create_conversations_and_messages.py
├── pyproject.toml
├── src/llm_chat_application/app/
│   ├── main.py                       # FastAPI app, /, /health, router registration
│   ├── api/routes/conversations.py   # /conversations HTTP endpoints
│   ├── clients/
│   │   ├── http_client.py            # httpx.AsyncClient factory
│   │   └── llm_client.py             # OpenAI-compatible chat completions client
│   ├── core/
│   │   ├── config.py                 # Pydantic BaseSettings (.env loader)
│   │   └── lifescycle.py             # FastAPI lifespan (HTTP client + DB disposal)
│   ├── db/
│   │   ├── base.py                   # SQLAlchemy DeclarativeBase
│   │   ├── engine.py                 # Async engine & pool configuration
│   │   └── sessions.py               # Async session maker & get_db dependency
│   ├── dependencies/http.py          # get_http_client dependency
│   ├── exceptions/
│   │   ├── conversation_exceptions.py
│   │   └── llm_exceptions.py
│   ├── helpers/
│   │   ├── context.py                # Conversation context and token budgeting
│   │   └── prompts.py                # Default system prompt
│   ├── models/
│   │   ├── conversations.py
│   │   └── messages.py
│   ├── schemas/
│   │   ├── conversation.py           # API request/response schemas
│   │   └── llm.py                    # Provider request/response schemas
│   ├── services/conversation_service.py
│   └── static/index.html             # Conversation Lab SPA
└── tests/
    ├── test_conversation_service.py
    ├── test_db.py
    ├── test_frontend.py
    ├── test_http_client.py
    └── test_llm_client.py
```

## Known implementation notes

- `GET /health` uses `status_code=201` and returns a Python `set` instead of a
  JSON `dict`.
- `core/lifescycle.py` has a spelling typo in its filename. It also uses a
  hardcoded `timeout=50` instead of `settings.timeout`.
- `llm_client` passes `url=f"{settings.base_url}/chat/completions"` even though
  the HTTP client is already configured with `base_url=settings.base_url`.
- Only `LLMHttpError` is mapped to an HTTP response in `conversations.py`.
  `LLMTruncationError`, `LLMContentFilterError`, and generic `LLMException`
  currently propagate unhandled.
- `ChatCompletionResponse` declares `_id`, `_object`, and `_created_at` with
  leading underscores, which Pydantic treats as private attributes rather than
  validated JSON fields.
