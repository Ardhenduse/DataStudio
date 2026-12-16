# DataStudio — Local AI-Powered PostgreSQL Analyst

**DataStudio** is a locally hosted, privacy-first AI database analytics platform. Users ask natural-language questions about their PostgreSQL database and receive structured answers, transparent SQL queries, paginated data tables, KPI cards, and interactive visualizations—powered by **Google ADK (Agent Development Kit)** and **Gemma 4** running locally via **Ollama**.

See [ARCHITECTURE.md](./ARCHITECTURE.md) for the full system design, agent workflow, and security model.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 16 (App Router), TypeScript, Tailwind CSS v4, TanStack Query, Recharts, Lucide Icons |
| **Backend** | Python 3.13, FastAPI, SQLAlchemy 2 (async), asyncpg, Pydantic v2, Argon2, JWT, sqlglot |
| **Agentic AI** | Google ADK (`google-adk`) + LiteLLM + Local Ollama (`gemma4`) |
| **Database** | PostgreSQL 18 (`DataStudioDB`) |

---

## Prerequisites

1. **PostgreSQL** (e.g., PostgreSQL 18 running locally with database `DataStudioDB`)
2. **Ollama** installed locally with `gemma4` pulled:
   ```bash
   ollama serve
   ollama pull gemma4
   ```
3. **Python 3.12+**
4. **Node.js 20+** and **pnpm**

---

## Quick Start (Local Development)

### 1. Backend Setup (`http://localhost:8000`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Configure `backend/.env` (copy from `backend/.env.example`):
```env
DATABASE_HOST=localhost
DATABASE_PORT=5433
DATABASE_NAME=DataStudioDB
DATABASE_USER=postgres
DATABASE_PASSWORD=sa123@123
READONLY_DATABASE_USER=datastudio_readonly
READONLY_DATABASE_PASSWORD=datastudio_ro_sa123
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gemma4
```

Initialize the `datastudio_app` schema, read-only role (`datastudio_readonly`), and sample business tables:
```powershell
python scripts\init_db.py
python scripts\seed_business_db.py   # Optional: creates sample regions, customers, employees, products, orders, payments
```

Start the FastAPI server:
```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Swagger UI: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

### 2. Frontend Setup (`http://localhost:3000`)

```powershell
cd frontend\data-studio-web
pnpm install
pnpm dev
```

Open **http://localhost:3000** in your browser.

---

## Security Architecture

1. **Schema Isolation**: All application metadata (`users`, `refresh_tokens`, `conversations`, `messages`, `query_logs`) lives in `datastudio_app`.
2. **Read-Only PostgreSQL Role**: AI-generated SQL runs exclusively as `datastudio_readonly`, which has `SELECT` only on business schemas (`public`) and **zero privileges** on `datastudio_app`.
3. **AST Validation (`sqlglot`)**: Every AI-generated query is parsed as PostgreSQL AST to reject DML/DDL (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, multi-statements, system catalogs) and enforce `LIMIT` + `statement_timeout`.
4. **User-Level Data Isolation**: Every conversation, message, and query log is scoped to the authenticated `user_id`.

---

## Running Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

```powershell
cd frontend\data-studio-web
pnpm build
```
