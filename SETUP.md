<p align="left">
  <a href="README.md">📖 Overview</a> &nbsp;|&nbsp;
  <b>⚙️ Setup Instructions</b> &nbsp;|&nbsp;
  <a href="ARCHITECTURE.md">🏗️ Architecture</a> &nbsp;|&nbsp;
  <a href="API.md">🔌 API Reference</a>
</p>

---

# Setup Instructions

This guide covers local development setup. The app currently needs a terminal,
Ollama (or another compatible LLM service), and a PostgreSQL database. It is not
a one-click installer.

## Requirements

- Python `3.14` or newer
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
- [Ollama](https://ollama.com/download) for the default local model
- A PostgreSQL database (for example, a hosted [Neon](https://neon.tech/)
  database)

## 1. Download the project

Clone the repository or download and extract its ZIP from GitHub. Run all
commands below from the project folder.

## 2. Install and prepare Ollama

Install Ollama and make sure it is running. Download the model used by the
example configuration:

```bash
ollama pull qwen3:4b
```

Keep Ollama running while using the app. On Windows or macOS, open the Ollama
app. On Linux, start the Ollama service.

If using a different OpenAI-compatible service, set `BASE_URL`, `API_KEY`, and
`MODEL` to that service's values instead.

## 3. Configure environment variables

Copy `.env.example` to `.env` in the project folder. Edit `.env` and replace
both database URL placeholders with connection URLs for your PostgreSQL
database. The application uses the pooled URL; Alembic migrations use the
direct, unpooled URL.

The default Ollama settings are:

```dotenv
MODEL="qwen3:4b"
API_KEY="ollama"
BASE_URL="http://127.0.0.1:11434/v1"
MAX_TOKENS=1500
TIMEOUT=30
MAX_TOKENS_MODEL=8192
```

Add your PostgreSQL connection URLs as well:

```dotenv
DATABASE_URL="postgresql+asyncpg://USER:PASSWORD@HOST/DATABASE"
DATABASE_URL_UNPOOLED="postgresql+asyncpg://USER:PASSWORD@HOST/DATABASE"
```

Replace `USER`, `PASSWORD`, `HOST`, and `DATABASE` with the values from your
database provider. Follow the provider's instructions for any required SSL
settings. Do not commit `.env` or share it; it contains database credentials.

All settings are required by the application:

| Variable | Purpose |
| --- | --- |
| `MODEL` | Model name sent to the LLM service. For the example Ollama setup, use `qwen3:4b`. |
| `API_KEY` | Bearer token for the LLM service. Ollama's local endpoint uses `ollama` in the example. |
| `BASE_URL` | Base URL of the OpenAI-compatible API. |
| `MAX_TOKENS` | Maximum generated response tokens; also reserved when selecting conversation history. |
| `TIMEOUT` | Timeout value loaded from configuration. The HTTP client currently uses a hardcoded 50-second timeout. |
| `MAX_TOKENS_MODEL` | Token budget used by the context builder when selecting conversation history. |
| `DATABASE_URL` | Pooled PostgreSQL URL used by the running application (`postgresql+asyncpg://...`). |
| `DATABASE_URL_UNPOOLED` | Direct PostgreSQL URL used by Alembic migrations (`postgresql+asyncpg://...`). |

Settings are loaded from `.env` by `pydantic-settings`; unknown extra variables
are ignored.

The model name must match the model downloaded with Ollama. Do not include
trailing spaces in it.

## 4. Install dependencies and create the database tables

Install the project dependencies:

```bash
uv sync
```

Run the Alembic migration to create the database tables:

```bash
uv run alembic upgrade head
```

Alembic reads `DATABASE_URL_UNPOOLED`. Make sure it is set before running the
migration.

## 5. Start the application

```bash
uv run uvicorn llm_chat_application.app.main:app --reload
```

Keep the terminal open while using the app. Open
[http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The interactive
API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Run the tests

```bash
uv run pytest
```

## Troubleshooting

- **Ollama connection error:** Make sure Ollama is running and that `BASE_URL`
  is `http://127.0.0.1:11434/v1`.
- **Model not found:** Run `ollama pull qwen3:4b` and make sure `MODEL` matches
  the downloaded model name exactly.
- **Database connection error:** Check both database URLs and any SSL settings
  required by your PostgreSQL provider.
- **Missing settings on startup:** Confirm `.env` exists and every required
  variable above has a value.
