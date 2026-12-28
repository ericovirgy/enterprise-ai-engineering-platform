<img src="assets/icon.svg" width="64" height="64" alt="">

# Enterprise AI Engineering Platform

[![CI](https://github.com/ericovirgy/enterprise-ai-engineering-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/ericovirgy/enterprise-ai-engineering-platform/actions/workflows/ci.yml)

A reference application showing how to put **controls around AI agents and RAG**
in an enterprise setting: an agent cannot change anything until a second person
approves the exact action, documents are only retrieved if the caller is allowed
to read them, and AI systems, risks and controls are tracked in one place.

> **Status: portfolio / demonstration project.** It runs locally with synthetic
> data and DEMO identities. It is not production ready. The agent's reasoning is
> deterministic (no LLM) and its only tool writes a demo ticket to the database.

![Approval inbox: a second person reviews the exact tool arguments before anything runs](assets/screenshots/approvals.png)

## What you can do with it

| Area | What it does |
| --- | --- |
| **Agent workflow** | A LangGraph run proposes a tool call, pauses for human approval and resumes from a PostgreSQL checkpoint, even after a restart |
| **Human approval** | Tenant-bound, role-checked, no self-approval, expires after one hour, single use, arguments verified by hash |
| **Knowledge (RAG)** | Upload PDF, DOCX, TXT or Markdown; lexical, vector (pgvector) or hybrid search; answers with citations from a local Ollama model |
| **AI governance** | Register AI systems, risks (likelihood x impact) and controls; dashboard summary |
| **Audit trail** | Agent decisions, document ingestion, access changes and governance writes are recorded per tenant |

## Screenshots

| Agent run completed | Governance dashboard |
| --- | --- |
| ![Agent runs](assets/screenshots/agent-runs.png) | ![Governance](assets/screenshots/governance.png) |
| **Tool registry and audit trail** | **Agent lab** |
| ![Tools and audit](assets/screenshots/tools-audit.png) | ![Agent lab](assets/screenshots/agent-lab.png) |

The sample documents in `demo/rag-documents` are in English and Portuguese.

## How the approval flow works

```mermaid
sequenceDiagram
    actor Operator
    actor Approver
    participant API as FastAPI
    participant Graph as LangGraph
    participant DB as PostgreSQL
    Operator->>API: POST /api/v1/agents/runs
    API->>Graph: start run
    Graph->>DB: proposal + approval (PENDING) + checkpoint
    API-->>Operator: WAITING_FOR_APPROVAL
    Approver->>API: POST /api/v1/approvals/{id}/approve
    API->>DB: check tenant, role, not requester, not expired
    API->>Graph: resume from checkpoint
    Graph->>DB: verify argument hash, create ticket (once)
    Graph->>DB: run result + audit event
    API-->>Approver: COMPLETED
```

## Architecture

```mermaid
flowchart LR
    UI[React + Vite] -->|/api, /v1| API[FastAPI]
    API --> AUTH[Identity and roles]
    API --> AG[LangGraph agents]
    API --> KN[Knowledge / RAG]
    API --> GOV[Governance]
    AG --> PG[(PostgreSQL + pgvector)]
    KN --> PG
    GOV --> PG
    KN --> OL[Ollama, local]
```

**Stack:** Python 3.13, FastAPI, SQLAlchemy 2, Alembic, psycopg 3, LangGraph,
PostgreSQL 18 + pgvector, Ollama, React 19, TypeScript, Vite, pytest, Vitest, Ruff.

```
apps/api/src/enterprise_platform/
  agents/     workflow, checkpointer, approval and run APIs, tool registry
  core/       configuration, identity, audit, embeddings
  domains/    knowledge (RAG), governance, evaluation
apps/api/migrations/   Alembic schema
apps/web/              React interface
demo/rag-documents/    synthetic documents to upload
docs/                  design notes (governance, Entra ID)
```

## Quick start with containers

```bash
mkdir -p secrets && chmod 700 secrets
openssl rand -hex 24 > secrets/postgres_password
chmod 644 secrets/postgres_password   # readable by the non-root container user
podman compose up --build             # or: docker compose up --build
```

Open <http://127.0.0.1:5173>. API documentation: <http://127.0.0.1:8000/docs>.
The `migrate` service creates the schema and loads the demo data.

For RAG inside containers, Ollama on the host must be reachable from them. Set
`COMPOSE_OLLAMA_BASE_URL` if `host.containers.internal:11434` does not work.

## Run without containers

Requirements: Python 3.13 with [uv](https://docs.astral.sh/uv/), Node 22.12+,
PostgreSQL with the pgvector extension, `libmagic`, and (for RAG) Ollama.

```bash
cp .env.example .env
```

Edit `.env` so that it points to your database, or set `DATABASE_URL`. The role
running the first migration must be allowed to `CREATE EXTENSION vector`.

```bash
uv sync --project apps/api
uv run --project apps/api alembic upgrade head
uv run --project apps/api python -m enterprise_platform.seed_demo
uv run --project apps/api uvicorn enterprise_platform.main:app --reload
```

In a second terminal:

```bash
cd apps/web
npm ci
npm run dev
```

### Ollama models (Knowledge features only)

```bash
ollama pull bge-m3      # embeddings, 1024 dimensions
ollama pull llama3.2    # answers
```

Without Ollama, uploads, questions and vector or hybrid search return `503`.
`POST /v1/knowledge/search` with `"mode": "lexical"` still works on indexed documents.

## Try the demo (2 minutes)

1. **Agent Lab**, as `demo-operator`: start a run. It stops at `WAITING_FOR_APPROVAL`.
2. Switch the identity to `demo-approver`, open **Approvals** and approve it.
3. **Agent Runs** shows `COMPLETED` with the ticket id; **Tools** shows the audit trail.
4. Start another run and reject it: no ticket is created.
5. **Knowledge**: upload a file from `demo/rag-documents/` and ask about it.
   Switch to `demo-other-tenant` and ask again: nothing is returned.

| Demo identity (bearer token) | Tenant | Role |
| --- | --- | --- |
| `demo-operator` (default) | 1 | operator |
| `demo-approver` | 1 | approver |
| `demo-admin` | 1 | admin |
| `demo-other-tenant` | 2 | admin |

These are public identifiers for local use, not credentials.

## Tests

Database tests **empty every table**: point them only at a disposable database.
Without `TEST_DATABASE_URL` they are skipped.

```bash
TEST_DATABASE_URL=postgresql+psycopg://USER@localhost:5432/enterprise_ai_test \
  uv run --project apps/api pytest apps/api
uv run --project apps/api ruff check apps/api
cd apps/web && npm test && npm run build
```

The database tests use a real PostgreSQL but **fake embedding and chat models**,
and the Entra test signs tokens with a local key. They do not measure answer quality.

## Security design

- The tenant and user always come from the authenticated identity, never from the request.
- Tools are denied by default; arguments are validated against a schema.
- Approvals are re-checked inside the transaction that executes the action.
- Document permissions are applied in SQL before retrieval.
- Retrieved text is treated as untrusted data in the model prompt. This reduces,
  but does not eliminate, prompt injection risk.
- `DEMO` and `MOCK` modes are refused when `ENVIRONMENT=production`.
- Services bind to `127.0.0.1` by default.

## Known limitations

- **No real sign-in.** `ENTRA` mode validates tokens but has no user or tenant
  mapping, so it rejects every request (fails closed). The UI has no login flow.
- **No real agent intelligence.** Deterministic DEMO logic, one write tool.
- **Evaluation is not wired up.** `domains/evaluation` contains a dataset and metric
  code, but its retrieval step is a placeholder, so its numbers mean nothing.
- The model registry table has no API.
- Governance exposes creation of systems, risks and controls, reads of systems and
  risks, and a dashboard. Updates, evidence and EU AI Act screening exist in the
  service layer without HTTP routes. Nothing here is a compliance assessment or
  legal advice.
- In DEMO mode anyone who can reach the API can pick any identity, including admin.
  Never expose it to a network.
- Uploads are processed synchronously; original files are not stored, so there is
  no reprocessing. Full-text search has no index.
- ORM models do not declare every index in the migrations, so `alembic check`
  reports differences.
- No rate limiting, TLS, metrics exporter or production web server.

## License

No license file has been published yet, so no permission to reuse the code is granted.
