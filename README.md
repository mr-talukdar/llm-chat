# LLM Streaming Chat Application

An async FastAPI chat backend powered by an OpenAI-compatible Chat Completions API, PostgreSQL (via Neon / SQLAlchemy async + Alembic), and a lightweight single-page web UI (**Conversation Lab**).

## Tech Stack

- **Runtime & Packaging:** Python `>=3.14`, `uv`
- **Web Framework:** FastAPI, Uvicorn
- **HTTP Client:** `httpx.AsyncClient` (lifecycle-managed connection pool)
- **Database & Migrations:** PostgreSQL, SQLAlchemy 2.x (`asyncio` + `asyncpg`), `sqlalchemy-async-session-factory`, Alembic
- **Validation & Config:** Pydantic v2, `pydantic-settings`
- **Testing:** `pytest`, `pytest-asyncio`

---

## Current Progress

### Completed

- [x] **Configuration & App Lifecycle** — Environment-based settings (`core/config.py`) and FastAPI `lifespan` manager (`core/lifescycle.py`) creating a pooled `httpx.AsyncClient` on startup and disposing the async DB engine on shutdown.
- [x] **HTTP & LLM Client Layer** — Pooled async HTTP client factory and OpenAI-compatible `llm_client` with Pydantic request/response validation, `finish_reason` checks (`stop`, `length`, `content_filter`), and typed `LLMException` subclasses.
- [x] **Database & Migrations** — Async SQLAlchemy engine/session factory, `Conversation` and `Message` ORM models with `CASCADE` delete, and initial Alembic migration (`e5548c7b6367_create_conversations_and_messages.py`).
- [x] **Conversation Service & API Routes** — Create conversations, fetch message history, and send messages with full conversation context persisted alongside prompt/completion token usage.
- [x] **Static Frontend UI** — Single-page HTML/CSS/JS client (`app/static/index.html`) served at `/` for creating, loading, and chatting in conversations.
- [x] **Unit Tests** — Test suites covering the DB configuration/session lifecycle, HTTP client factory, LLM client behavior, conversation service, and root frontend serving.

### Planned / Not Yet Implemented

- [ ] List/rename/delete conversation endpoints (`GET /conversations`, `PATCH`, `DELETE`).
- [ ] Streaming LLM responses (SSE).
- [ ] Auth / multi-user isolation and conversation ownership.
- [ ] Context-window management / truncation for long conversations.
- [ ] Full exception-to-HTTP mapping for `LLMTruncationError`, `LLMContentFilterError`, and generic `LLMException`.
- [ ] Configurable `temperature` and system prompts (currently `temperature=0.9` is hardcoded).

---

## System Design

### High-Level Architecture

```mermaid
flowchart LR
    UI["Conversation Lab\n(static/index.html)"] -->|HTTP / JSON| API["FastAPI App\n(main.py)"]
    API --> Health["GET /health"]
    API --> Router["Conversation Router\n(api/routes/conversations.py)"]

    Router --> Service["Conversation Service\n(services/conversation_service.py)"]
    Router -->|Depends| DBDep["get_db\n(db/sessions.py)"]
    Router -->|Depends| HTTPDep["get_http_client\n(dependencies/http.py)"]

    Service --> Models["ORM Models\n(Conversation, Message)"]
    Service --> LLMClient["llm_client\n(clients/llm_client.py)"]

    Models --> Engine["Async Engine\n(db/engine.py)"]
    Engine --> PG[("PostgreSQL / Neon")]

    LLMClient --> HTTPClient["Shared httpx.AsyncClient\n(app.state.http_client)"]
    HTTPClient --> Provider["OpenAI-Compatible\n/chat/completions API"]

    Lifespan["lifespan\n(core/lifescycle.py)"] -.->|creates / closes| HTTPClient
    Lifespan -.->|disposes on shutdown| Engine
```

### Resource Lifecycle

1. **Startup (`core/lifescycle.py`):** Initializes a shared `httpx.AsyncClient` (`max_connections=50`, `max_keepalive_connections=20`, `timeout=50`) and stores it on `app.state.http_client`.
2. **Per Request:**
   - `get_http_client` returns `req.app.state.http_client`.
   - `get_db` yields an `AsyncSession` (`expire_on_commit=False`) from the pooled async engine (`pool_size=5`, `max_overflow=5`, `pool_pre_ping=True`) and closes it in a `finally` block.
3. **Shutdown:** Closes the `httpx.AsyncClient` and calls `await db_engine.dispose()`.

### Message Send Flow (`POST /conversations/{conversation_id}/messages`)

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
    S->>S: Build ChatCompletionRequest (history + new user message)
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

> Messages are only committed **after** the LLM call succeeds, preventing orphaned user turns when the upstream provider fails.

---

## Database Schema

Defined in `app/models/conversations.py`, `app/models/messages.py`, and migrated via `migrations/versions/e5548c7b6367_create_conversations_and_messages.py`:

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

---

## API Reference

| Method | Path                                        | Request Body                           | Response                    | Notes                                                                                                                                         |
| ------ | ------------------------------------------- | -------------------------------------- | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET`  | `/`                                         | —                                      | `text/html`                 | Serves Conversation Lab (`app/static/index.html`); excluded from OpenAPI schema.                                                              |
| `GET`  | `/health`                                   | —                                      | Health message              | Verifies `app.state.http_client` dependency. Currently uses `status_code=201`.                                                                |
| `POST` | `/conversations`                            | `{"title": string \| null}`            | `ConversationResponseModel` | Defaults `title` to `"NewConversation"` when omitted/`null`.                                                                                  |
| `GET`  | `/conversations/{conversation_id}/messages` | —                                      | `ListMessagesResponseModel` | Messages ordered by `id ASC`. Returns `404` if conversation does not exist.                                                                   |
| `POST` | `/conversations/{conversation_id}/messages` | `{"content": string}` (`min_length=1`) | `MessageResponseModel`      | Sends full history + new message to LLM, persists both turns and token usage. Returns `404` (missing conversation) or `502` (`LLMHttpError`). |

---

## Project Structure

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

---

## Configuration

Settings are loaded from a `.env` file via `pydantic-settings` (`extra="ignore"`). All fields below are required:

| Variable                | Type        | Purpose                                                  |
| ----------------------- | ----------- | -------------------------------------------------------- |
| `MODEL`                 | `str`       | LLM model identifier sent in completion requests         |
| `API_KEY`               | `SecretStr` | Bearer token for the LLM provider                        |
| `BASE_URL`              | `str`       | Base URL of the OpenAI-compatible API                    |
| `MAX_TOKENS`            | `int`       | Maximum completion tokens per request                    |
| `TIMEOUT`               | `int`       | Timeout setting loaded in config                         |
| `DATABASE_URL`          | `str`       | Pooled async PostgreSQL URL (`postgresql+asyncpg://...`) |
| `DATABASE_URL_UNPOOLED` | `str`       | Direct/unpooled PostgreSQL URL (e.g., for migrations)    |

---

## Running Locally

```bash
# Install dependencies
uv sync

# Apply database migrations
uv run alembic upgrade head

# Start the development server
uv run uvicorn llm_chat_application.app.main:app --reload
```

Open `http://127.0.0.1:8000/` for the web UI, or `http://127.0.0.1:8000/docs` for interactive OpenAPI documentation.

### Running Tests

```bash
uv run pytest
```

---

## Known Rough Edges

- `GET /health` uses `status_code=201` and returns a Python `set` instead of a JSON `dict`.
- `core/lifescycle.py` has a minor spelling typo in the filename, and `lifespan` uses a hardcoded `timeout=50` rather than `settings.timeout`.
- `llm_client` passes `url=f"{settings.base_url}/chat/completions"` even though `http_client` is already configured with `base_url=settings.base_url`.
- Only `LLMHttpError` is mapped to an HTTP response in `conversations.py`; `LLMTruncationError`, `LLMContentFilterError`, and generic `LLMException` currently propagate unhandled.
- `ChatCompletionResponse` declares `_id`, `_object`, and `_created_at` with leading underscores, which Pydantic treats as private attributes rather than validated JSON fields.
