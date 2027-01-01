<p align="left">
  <b>📖 Overview</b> &nbsp;|&nbsp;
  <a href="SETUP.md">⚙️ Setup Instructions</a> &nbsp;|&nbsp;
  <a href="ARCHITECTURE.md">🏗️ Architecture</a> &nbsp;|&nbsp;
  <a href="API.md">🔌 API Reference</a>
</p>

---

# LLM Streaming Chat Application

An async FastAPI chat application with a lightweight web interface called
**Conversation Lab**. It connects to an OpenAI-compatible chat completions API,
stores conversations in PostgreSQL, and includes a simple browser-based UI.

## Features

- Create conversations and send messages from the Conversation Lab web UI.
- Store conversations and message history in PostgreSQL.
- Send recent conversation history and a system prompt to the language model.
- Limit the conversation context to fit a configured token budget.
- Track prompt and completion token usage.
- Use Ollama locally or another OpenAI-compatible chat completions API.

## Architecture summary

The browser sends requests to a FastAPI application. Conversation services load
and save messages in PostgreSQL and call an OpenAI-compatible API through a
shared async HTTP client. The app includes Alembic migrations and a static
single-page frontend.

See [Architecture](ARCHITECTURE.md) for the component diagram, request flow,
database schema, resource lifecycle, and project structure.

## Tech stack

- **Runtime and packaging:** Python `>=3.14`, `uv`
- **Web framework:** FastAPI, Uvicorn
- **HTTP client:** `httpx.AsyncClient`
- **Database and migrations:** PostgreSQL, SQLAlchemy 2.x (`asyncio` and
  `asyncpg`), `sqlalchemy-async-session-factory`, Alembic
- **Configuration and validation:** Pydantic v2, `pydantic-settings`
- **Frontend:** Static HTML, CSS, and JavaScript
- **Testing:** `pytest`, `pytest-asyncio`

## Project status

Implemented:

- Environment-based configuration and application lifecycle management.
- OpenAI-compatible LLM client with request/response validation and completion
  status checks.
- Async database engine, conversation/message models, and initial migration.
- Conversation creation, message history, and sending messages with context.
- System prompt and approximate context-window budgeting.
- Conversation Lab frontend and focused unit tests.

Not yet implemented:

- List, rename, and delete conversation endpoints.
- Streaming responses (SSE).
- Authentication and multi-user conversation ownership.
- Runtime-configurable temperature and system prompt.

## Documentation

- [Setup Instructions](SETUP.md): prerequisites, Ollama, environment settings,
  database setup, migrations, and running the app.
- [Architecture](ARCHITECTURE.md): architecture, request lifecycle, database
  schema, project structure, and implementation notes.
- [API Reference](API.md): routes, request/response shapes, and behavior.
