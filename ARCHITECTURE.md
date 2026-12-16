# DataStudio Architecture Document

## 1. System Overview

**DataStudio** is a locally hosted, AI-powered PostgreSQL database analyst. Users ask natural-language questions about their PostgreSQL database and receive structured answers, transparent SQL queries, paginated data tables, KPI metrics, and interactive visualizations.

All AI inference runs locally via **Ollama** (`gemma4`) orchestrated by **Google ADK (Agent Development Kit)**. No external cloud AI APIs or hosted databases are used.

```text
+-------------------------------------------------------------------+
|                   Frontend: DataStudio Web                        |
|        Next.js 16 (App Router) + TypeScript + Tailwind v4         |
|     TanStack Query | Recharts | Lucide Icons | Theme Provider     |
+---------------------------------+---------------------------------+
                                  | REST + SSE (JSON over HTTP)
                                  v
+-------------------------------------------------------------------+
|                   Backend: DataStudio API                         |
|                  FastAPI + Python 3.13 + Pydantic                 |
|  +--------------+  +------------------+  +---------------------+  |
|  | Auth & Users |  | Chat & History   |  | Database Explorer   |  |
|  | JWT + Argon2 |  | User-Isolated DB |  | Schema Discovery    |  |
|  +--------------+  +------------------+  +---------------------+  |
|                                                                   |
|  +-------------------------------------------------------------+  |
|  |            Google ADK Multi-Agent Orchestration             |  |
|  |  Orchestrator -> Schema Agent -> SQL Agent -> Viz Planner   |  |
|  |            (LiteLLM -> Local Ollama: gemma4)                |  |
|  +------------------------------+------------------------------+  |
|                                 | sqlglot AST Validator           |
|                                 v                                 |
|  +-------------------------------------------------------------+  |
|  |           Read-Only SQL Executor (asyncpg pool)             |  |
|  +------------------------------+------------------------------+  |
+---------------------------------+---------------------------------+
                                  |
         +------------------------+------------------------+
         | (App RW: datastudio_app)                        | (Analytics RO: public / business schemas)
         v                                                 v
+-------------------------------------------------------------------+
|                  PostgreSQL 18 (DataStudioDB)                     |
|  Schema: datastudio_app          |  Schema: public (and user DBs) |
|  - users                         |  - Business tables & views     |
|  - refresh_tokens                |  - Accessed ONLY via           |
|  - conversations                 |    datastudio_readonly role    |
|  - messages                      |                                |
|  - query_logs                    |                                |
+-------------------------------------------------------------------+
```

---

## 2. Application Separation & Directory Structure

```text
DataStudio/
├── ARCHITECTURE.md
├── README.md
├── docker-compose.yml
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, lifespan, middleware, health
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic BaseSettings (.env)
│   │   │   ├── logging.py          # Structured logging + request IDs
│   │   │   └── security.py         # Argon2 hashing, JWT access/refresh tokens
│   │   ├── database/
│   │   │   ├── connection.py       # Async SQLAlchemy engine (app) + asyncpg RO pool
│   │   │   ├── models.py           # ORM models in `datastudio_app` schema
│   │   │   ├── schema_inspector.py # Live PostgreSQL metadata + relationship cache
│   │   │   ├── sql_validator.py    # sqlglot AST validator (SELECT-only, no system/app tables)
│   │   │   └── query_executor.py   # Read-only execution, timeout, row cap
│   │   ├── agents/
│   │   │   ├── model_factory.py    # Google ADK LiteLlm adapter for local Ollama
│   │   │   ├── agent_tools.py      # ADK FunctionTools for schema & RO SQL execution
│   │   │   ├── schema_agent.py     # Schema discovery sub-agent
│   │   │   ├── query_agent.py      # SQL generation & error-recovery sub-agent
│   │   │   ├── visualization_agent.py # Dynamic chart/table/KPI selector
│   │   │   └── data_agent.py       # Main Google ADK Orchestrator + Runner
│   │   ├── schemas/                # Pydantic request/response DTOs
│   │   ├── services/               # Auth, Chat, Dashboard business logic
│   │   └── api/routes/             # auth, chat, database, query, dashboard, health
│   ├── scripts/                    # DB init, read-only role setup, optional sample data
│   ├── tests/                      # Unit & integration tests
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── data-studio-web/            # Next.js 16 TypeScript application
        ├── app/
        │   ├── (auth)/login/
        │   ├── (auth)/signup/
        │   └── (dashboard)/
        │       ├── dashboard/      # Analytics overview & recent activity
        │       ├── chat/           # Conversational AI analyst
        │       ├── explorer/       # Interactive Database Schema Explorer
        │       ├── history/        # Searchable conversation history
        │       └── settings/       # Ollama/DB status, theme, user profile
        ├── components/             # Modular UI, charts, tables, SQL viewer, sidebar
        ├── hooks/                  # React Query hooks & auth state
        ├── lib/                    # API client with token refresh, CSV export, formatters
        ├── services/               # Typed API service functions
        └── types/                  # TypeScript interfaces matching backend Pydantic models
```

---

## 3. Google ADK Agentic Workflow

The AI subsystem is built with **Google ADK (`google-adk`)** using `LiteLlm` pointed at the local Ollama server (`OLLAMA_BASE_URL`, default `http://localhost:11434`, model `gemma4`).

### 3.1 Agent Roles
1. **Main Orchestrator Agent (`DataStudioOrchestrator`)**:
   - Receives the user's natural language question along with recent conversation turns (including previous SQL and visualization context for follow-ups).
   - Decides whether the question is conversational/clarification or requires database analysis.
   - Coordinates `SchemaInspectorAgent` and `SqlAnalystAgent` tools, then passes the result to `VisualizationPlanner`.
2. **Database Schema Agent (`SchemaInspectorAgent`)**:
   - Uses ADK tools (`get_database_schemas`, `get_tables`, `get_table_schema`, `get_table_relationships`, `get_sample_records`) to inspect only relevant tables/columns—never dumping the entire database.
3. **SQL Query Generation & Execution Agent (`SqlAnalystAgent`)**:
   - Generates PostgreSQL `SELECT` queries (supporting `JOIN`s, CTEs, aggregations, window functions, `GROUP BY`, `HAVING`, `ORDER BY`, `LIMIT`).
   - Calls `execute_readonly_sql(sql)` which enforces `sqlglot` AST validation before running on the `datastudio_readonly` role.
   - If PostgreSQL returns a syntax/column error or validation rejects a query, the agent inspects the error and retries up to `MAX_SQL_RETRIES` (3) times.
4. **Visualization Agent (`VisualizationPlanner`)**:
   - Inspects the user's intent (including explicit chart requests like *"show as a pie chart"*), column data types, and row count.
   - Selects `response_type` (`text`, `table`, `chart`, `metric`, `mixed`) and `visualization` config (`bar`, `horizontal_bar`, `line`, `pie`, `donut`, `area`, `scatter`, `kpi`, `table`).

### 3.2 Request Lifecycle
1. User sends `POST /api/chat/{conversation_id}/messages` (or `POST /api/chat/{conversation_id}/messages/stream` via SSE).
2. Backend verifies JWT and `conversation.user_id == current_user.id`.
3. User message is persisted to `datastudio_app.messages`.
4. Recent conversation history (including prior `generated_sql` and `visualization_config`) is loaded into the ADK session.
5. ADK `Runner` executes the agent workflow with bounded tool calls and retries.
6. Assistant message, `response_type`, `generated_sql`, `visualization_config`, and `query_metadata` are persisted to `datastudio_app.messages`, and execution stats are logged to `datastudio_app.query_logs`.
7. Standardized JSON response is returned to the frontend.

---

## 4. Database Design & Security Isolation (`DataStudioDB`)

All DataStudio internal tables live in a dedicated schema **`datastudio_app`** inside `DataStudioDB`, keeping business schemas (such as `public`) completely untouched.

### 4.1 Application Tables (`datastudio_app`)
- **`users`**: `id (UUID PK)`, `name`, `email (UNIQUE)`, `password_hash (Argon2)`, `is_active`, `created_at`, `updated_at`
- **`refresh_tokens`**: `id (UUID PK)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `token_hash (UNIQUE)`, `expires_at`, `revoked_at`, `created_at`
- **`conversations`**: `id (UUID PK)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `title`, `created_at`, `updated_at`
- **`messages`**: `id (UUID PK)`, `conversation_id (FK -> conversations.id ON DELETE CASCADE)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `role (user|assistant)`, `content`, `response_type`, `generated_sql`, `result_data (JSONB)`, `visualization_config (JSONB)`, `query_metadata (JSONB)`, `created_at`
- **`query_logs`**: `id (UUID PK)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `conversation_id (FK -> conversations.id ON DELETE SET NULL)`, `generated_sql`, `execution_status`, `execution_time_ms`, `row_count`, `error_message`, `created_at`

### 4.2 Multi-Layer SQL Security
1. **PostgreSQL Role Isolation**: AI queries execute using `datastudio_readonly`, which has `SELECT` only on business schemas and **zero privileges** on `datastudio_app`.
2. **AST Validation (`sqlglot`)**:
   - Single statement only.
   - Root must be `SELECT` / `UNION` (with optional `WITH` CTE).
   - Rejects DML/DDL (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `GRANT`, `REVOKE`, `COPY`, `SET`, `SELECT INTO`).
   - Blocks `datastudio_app`, `pg_catalog`, `pg_toast`, and `information_schema` in AI-generated SQL.
3. **Read-Only Transaction & Limits**:
   - Executed inside `BEGIN READ ONLY` with `SET LOCAL statement_timeout = '10000'` and automatic `LIMIT` capping (default max 1000 rows).

---

## 5. Frontend–Backend Communication

- **Base URL**: Configured via `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).
- **Authentication**: Bearer JWT access token in `Authorization` header + refresh token rotation via `POST /api/auth/refresh`.
- **Standardized AI Response Contract**:
  - `conversation_id`, `message_id`, `response_type` (`text` | `table` | `chart` | `metric` | `mixed`), `message`, `sql`, `data` (`columns`, `rows`), `visualization` (`type`, `x_axis`, `y_axis`, `series`, `title`, `value_key`, `label`), `metadata` (`row_count`, `execution_time_ms`, `truncated`).
- **Streaming**: `POST /api/chat/{conversation_id}/messages/stream` emits Server-Sent Events (`status`, `sql`, `result`, `error`, `done`) so the UI displays live agent progress.
