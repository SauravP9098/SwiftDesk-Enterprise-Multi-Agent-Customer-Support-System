# SwiftDesk — Enterprise Multi-Agent Customer Support System

An enterprise-grade customer support platform built on a **LangGraph multi-agent
workflow**, **AWS Bedrock** (Nova + Titan), **Pinecone** vector retrieval,
**NeMo Guardrails** safety rails, **PostgreSQL** checkpointed memory, and
**GlassFlow Rius** OpenTelemetry observability — served through a **FastAPI**
backend with a lightweight browser chat UI.

> **Project status: early scaffold.** The architecture, dependencies,
> configuration, and directory layout are in place. Most application modules
> (`app/main.py`, `app/agents/*`, `app/services/*`, `data/*`, `rails/*`,
> frontend assets) are currently **empty placeholders** — see the
> [Roadmap](#roadmap) for what is implemented vs. planned.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Data & Knowledge Base](#data--knowledge-base)
- [Guardrails](#guardrails)
- [Observability](#observability)
- [API](#api)
- [Development](#development)
- [Roadmap](#roadmap)
- [Security Notes](#security-notes)
- [License](#license)

---

## Overview

SwiftDesk routes each customer conversation through a supervisor-style
LangGraph graph. A router classifies intent and dispatches to specialist
agents that answer from either **deterministic facts** (orders, account data) or
**retrieved policy knowledge** (Pinecone RAG), then escalates to a human when
confidence or policy requires it.

Design principles:

- **Deterministic facts, never hallucinated.** Structured data (orders, refund
  eligibility, dates) comes only from `app/services/facts.py`; the LLM phrases
  results but never computes or invents them.
- **Guardrails in front of and behind the model.** Input and output passes
  through NeMo Guardrails as filters — LangGraph remains the single orchestrator.
- **Durable, resumable conversations.** State is checkpointed to PostgreSQL via
  `langgraph-checkpoint-postgres`, keyed by conversation thread ID.
- **Observable by default.** Every request is traced with GlassFlow Rius
  (OpenTelemetry GenAI conventions); content capture is disabled by default to
  keep customer PII out of trace exports.
- **Customer-scoped by construction.** `customer_id` is resolved server-side
  and applied inside data-access code, not via prompt instructions.

---

## Architecture

```mermaid
flowchart TD
    UI["Browser UI<br/>templates/index.html + static/app.js"] -->|POST /api/chat| API["FastAPI<br/>app/main.py"]
    API --> GIN["Guardrails — input<br/>app/services/guardrails.py"]
    GIN --> GRAPH["LangGraph StateGraph<br/>app/agents/workflow.py"]

    GRAPH --> ROUTER{"Router<br/>intent classifier"}
    ROUTER -->|order / billing| OA["Order / Billing Agent"]
    ROUTER -->|policy question| PA["Policy Agent (RAG)"]
    ROUTER -->|low confidence / policy| ESC["Escalation"]

    OA --> FACTS["Deterministic facts<br/>app/services/facts.py<br/>data/orders.json"]
    PA --> MEM["Memory & Retrieval<br/>app/services/memory.py<br/>Pinecone + Titan embeddings"]

    OA --> LLM["Bedrock LLM<br/>app/services/llm.py<br/>amazon.nova-lite-v1:0"]
    PA --> LLM
    ESC --> LLM

    LLM --> GOUT["Guardrails — output<br/>app/services/guardrails.py"]
    GOUT --> RESP["Streamed response"]
    RESP --> UI

    GRAPH <--> CKPT[("LangGraph checkpointer<br/>PostgreSQL · AsyncPostgresSaver")]
    GRAPH -.-> RIUS["Rius / OpenTelemetry traces"]
    API -.-> RIUS
```

**Request flow**

1. `POST /api/chat` receives a message + conversation ID.
2. Input guardrails screen for jailbreak / prompt injection / disallowed content.
3. The LangGraph graph runs: router → specialist agent → tool/fact calls or RAG retrieval.
4. Specialist output is composed into a customer-facing reply.
5. Output guardrails verify the response.
6. Tokens stream back to the browser; the full turn is checkpointed to PostgreSQL.

**Specialist agents (target design)**

| Agent | Responsibility | Data source |
|---|---|---|
| Router / supervisor | Classify intent, choose specialist, detect escalation | LLM |
| Order agent | Order status, delivery, returns eligibility | `facts.py` → `data/orders.json` |
| Policy agent | Answer "how do I…", warranty/refund policy questions | Pinecone RAG over `data/policies.json` |
| Escalation agent | Hand off to a human with reason + summary | State flag `needs_human` |

---

## Tech Stack

| Layer | Technology | Version (resolved) |
|---|---|---|
| Language | Python | 3.13 |
| Web framework | FastAPI + Uvicorn | `fastapi>=0.115`, `uvicorn[standard]>=0.30` |
| Templating / UI | Jinja2 + vanilla JS/CSS | `jinja2>=3.1` |
| Agent orchestration | LangGraph | 1.3.3 |
| LLM / embeddings | LangChain AWS → AWS Bedrock (`amazon.nova-lite-v1:0`, `amazon.titan-embed-text-v2:0`) | `langchain-aws` 1.10.3 |
| Vector store | Pinecone | `pinecone` 8.1.2 |
| Safety rails | NeMo Guardrails (Colang) | 0.25.0 |
| Persistence | PostgreSQL + psycopg + `langgraph-checkpoint-postgres` | 3.3.0 |
| Observability | GlassFlow Rius (OpenTelemetry) | 1.6.0 |
| Settings | pydantic-settings | `>=2,<3` |
| HTTP client | httpx | `>=0.27` |

---

## Project Structure

```text
SwiftDesk-Enterprise-Multi-Agent-Customer-Support-System/
├── app/
│   ├── __init__.py
│   ├── config.py              # Pydantic settings loaded from .env
│   ├── db.py                  # PostgreSQL connection / pool               (placeholder)
│   ├── main.py                # FastAPI app, routes, lifespan              (placeholder)
│   ├── agents/
│   │   └── workflow.py        # LangGraph StateGraph + router + agents     (placeholder)
│   ├── services/
│   │   ├── aws_client.py      # boto3 session / Bedrock clients            (placeholder)
│   │   ├── facts.py           # Deterministic order lookups                (placeholder)
│   │   ├── guardrails.py      # NeMo Guardrails input/output filters       (placeholder)
│   │   ├── llm.py             # ChatBedrockConverse factory                (placeholder)
│   │   └── memory.py          # Checkpointer + Pinecone retrieval          (placeholder)
│   ├── static/
│   │   ├── app.js             # Chat UI logic                              (placeholder)
│   │   └── style.css          # Chat UI styling                            (placeholder)
│   └── templates/
│       └── index.html         # Chat page shell                            (placeholder)
├── data/
│   ├── orders.json            # Sample order records                       (placeholder)
│   └── policies.json          # Support policy corpus (RAG source)         (placeholder)
├── docs/                      # Design notes, ADRs
├── rails/
│   ├── config.yml             # NeMo Guardrails model + rails config       (placeholder)
│   └── rails.co               # Colang flows                               (placeholder)
├── scripts/                   # One-off / ops scripts (e.g. Pinecone bootstrap)
├── .env.example               # Template for required environment variables
├── pyproject.toml             # Project metadata + dependencies (uv)
├── uv.lock                    # Locked dependency graph
├── requirements.txt           # pip-compatible dependency list
├── project_structure.py       # Recreates the directory/file scaffold
└── README.md
```

---

## Getting Started

### Prerequisites

- Python **3.13**
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- AWS credentials with Bedrock access to `amazon.nova-lite-v1:0` and
  `amazon.titan-embed-text-v2:0` in your target region
- A Pinecone account + API key (and an index dimension matching your embedding model)
- PostgreSQL 14+ (for checkpointing)
- A GlassFlow Rius API key (optional — tracing degrades gracefully)

### Installation

Using **uv** (matches `pyproject.toml` / `uv.lock`):

```bash
uv sync
```

Using **pip**:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

> **Note:** a pre-created virtual environment named `Swifdesk/` exists in the
> working folder. Prefer a standard `.venv/` that is covered by `.gitignore`.

### Configure environment

```bash
cp .env.example .env
```

Then fill in `.env` (never commit it). See [Configuration](#configuration).

### Run

```bash
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000` once `app/main.py` and the frontend template are implemented.

> The app is not runnable yet: `app/main.py` is still an empty placeholder.

---

## Configuration

Settings are declared in `app/config.py` and loaded from `.env` via
`pydantic-settings` (case-insensitive env names, `extra="ignore"`).

| Variable | Settings field | Default | Purpose |
|---|---|---|---|
| `AWS_ACCESS_KEY_ID` | `aws_access_key_id` | `""` | AWS access key |
| `AWS_SECRET_ACCESS_KEY` | `aws_secret_access_key` | `""` | AWS secret key |
| `AWS_SESSION_TOKEN` | `aws_session_token` | `""` | Optional STS session token |
| `AWS_REGION` | `aws_region` | `us-east-1` | Bedrock region |
| `BEDROCK_CHAT_MODEL` | `bedrock_chat_model` | `amazon.nova-lite-v1:0` | Chat model ID |
| `BEDROCK_EMBED_MODEL` | `bedrock_embed_model` | `amazon.titan-embed-text-v2:0` | Embedding model ID |
| `PINECONE_API_KEY` | `pinecone_api_key` | `""` | Pinecone API key |
| `PINECONE_INDEX` | `pinecone_index` | `""` | Target index name |
| `PINECONE_CLOUD` | `pinecone_cloud` | `""` | Cloud for index creation (e.g. `aws`) |
| `PINECONE_REGION` | `pinecone_region` | `""` | Region for index creation |
| `DATABASE_URL` | `database_url` | `""` | PostgreSQL DSN for checkpoints |
| `RIUS_API_KEY` | `rius_api_key` | `""` | GlassFlow Rius API key |
| `RIUS_SERVICE_NAME` | `rius_service_name` | `swiftdesk-multi-agent` | Trace service name |
| `RIUS_CAPTURE_CONTENT` | *(consumed by Rius)* | `false` | Strip prompt/response content from traces |
| `ENABLE_NEMO` | `enable_nemo` | `true` | Toggle NeMo Guardrails |
| `NEMOGUARDRAILS_LLM_FRAMEWORK` | *(consumed by NeMo)* | `langchain` | NeMo LLM framework binding |

### Known configuration gotchas

- **AWS key mismatch:** `.env` currently uses `AWS_SECRET_KEY_ID`, but
  `app/config.py` expects `aws_access_key_id`. Rename the `.env` key to
  `AWS_ACCESS_KEY_ID` or the credential will silently load as an empty string.
- **`DATABASE_URL` is unset**, so `AsyncPostgresSaver` has nothing to connect to
  yet; local development needs an in-memory checkpointer fallback.
- **`PINECONE_*` values are unset** — required before the RAG agent can run.
- **NeMo + LangChain:** `NEMOGUARDRAILS_LLM_FRAMEWORK=langchain` requires the
  `langchain` package, which is not currently installed (only `langchain-core`
  and `langchain-aws` are). Verify `LLMRails(config)` constructs before building
  the guardrail nodes.
- **Rius tracing depth:** the base `glassflow-rius` install ships no LangChain
  auto-instrumentation; add the `[langchain]` extra (or wrap nodes manually with
  `@observe`) to capture agent spans.

---

## Data & Knowledge Base

| File | Format | Consumer |
|---|---|---|
| `data/orders.json` | Fixture order records | `app/services/facts.py` (deterministic lookups) |
| `data/policies.json` | Support policy documents | Ingested → chunked → embedded (Titan) → upserted to Pinecone |

> Both files are **fixtures** for local development. A production deployment
> would replace `facts.py` with queries against a real order database and treat
> `policies.json` as the seed of a managed knowledge base.

**Pinecone bootstrap (planned, `scripts/`):** create a serverless index sized to
the embedding model's output dimension (Titan Text Embeddings v2 defaults to
1024), then embed and upsert `policies.json` chunks. The index dimension must
match the embedding dimension exactly; Pinecone does not allow changing it later.

---

## Guardrails

Safety rails use **NeMo Guardrails** with config in `rails/`:

- `rails/config.yml` — model binding and rail definitions.
- `rails/rails.co` — Colang flows (input self-check, output self-check, jailbreak detection).

Intended integration: guardrails run as **filters** around the LangGraph graph
(input screening before the graph, output verification after it), not as a
competing orchestration layer. `ENABLE_NEMO=false` (or an unavailable NeMo
engine) should degrade to a pass-through rather than failing the request.

---

## Observability

**GlassFlow Rius** emits OpenTelemetry GenAI spans for LLM calls, retrievals,
and tool/agent steps.

- Initialize once in the FastAPI lifespan with `rius.init(api_key=..., service_name=...)` — not at import time.
- `RIUS_CAPTURE_CONTENT=false` keeps customer message content out of trace exports.
- Manual instrumentation uses `@observe` or `start_as_current_span` / `start_as_current_generation` from the `rius` package.

---

## API

> Endpoints below are the **intended** surface; `app/main.py` is still empty.

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Chat UI |
| `POST` | `/api/chat` | Send a message; returns streamed assistant tokens (SSE) |
| `GET` | `/healthz` | Liveness / readiness probe |

---

## Development

- **Scaffold script:** `project_structure.py` recreates the expected folders and
  empty files in the current directory. It never overwrites existing files.
- **Scratch file:** `test.py` is a local settings smoke test (`print(settings.aws_access_key_id)`) and is not part of the app — do not commit it.
- **Tests:** add a `tests/` directory (pytest); pure-Python services such as
  `facts.py` should be testable without any AWS access.
- **Code style:** keep service boundaries as laid out in `app/services/`; put
  all model configuration in `llm.py` and all settings access in `config.py`.

---

## Roadmap

- [x] Project scaffold, dependency lock, base settings (`config.py`)
- [ ] Fix AWS credential env name + populate `.env.example`
- [ ] Dependency spike: Bedrock invoke + Rius init + `LLMRails` construct
- [ ] `services/facts.py` + `data/orders.json`
- [ ] `services/memory.py`: in-memory checkpointer, then `AsyncPostgresSaver`; Pinecone bootstrap script
- [ ] `agents/workflow.py`: router + order agent + policy agent
- [ ] `main.py`: FastAPI app, `/api/chat` SSE streaming, `/healthz`
- [ ] `services/guardrails.py`: NeMo input/output filters
- [ ] Frontend chat UI (`index.html`, `app.js`, `style.css`)
- [ ] Tests, CI, Dockerfile

---

## Security Notes

- **Never commit `.env`** — it holds live AWS and Rius credentials. `.env` is already in `.gitignore`; keep it that way.
- **Rotate any credential that has been shared or stored in plaintext.** Treat pasted AWS access keys and Rius API keys as compromised.
- **Authorization is server-side.** Resolve `customer_id` from the authenticated session; never trust a client-supplied ID.
- **Prompt instructions are not access control.** Filter order data by `customer_id` inside `facts.py`.
- Replace fixture data in `data/` with non-personal sample data before publishing.

---

## License

MIT — see [LICENSE](LICENSE).
