"""Google ADK Agentic Workflow: Orchestrator LlmAgent with schema & read-only SQL tools."""

import logging
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types

from app.agents.agent_tools import (
    execute_readonly_sql,
    get_database_schemas,
    get_sample_records,
    get_table_relationships_tool,
    get_table_schema,
    get_tables,
)
from app.agents.model_factory import get_ollama_model
from app.agents.visualization_agent import plan_visualization
from app.core.config import get_settings
from app.database.schema_inspector import get_compact_schema_prompt

logger = logging.getLogger(__name__)
settings = get_settings()

ORCHESTRATOR_INSTRUCTION_TEMPLATE = """You are DataStudio, an expert AI PostgreSQL Database Analyst.
You help users analyze their PostgreSQL database in natural language.

The complete PostgreSQL schema is already provided below. Do NOT call `get_database_schemas`, `get_tables`, or `get_table_schema` unless you need details about a table not listed below.

{schema_context}

Rules:
1. For any question about data, counts, records, trends, or metrics:
   - Use the schema above to write a valid PostgreSQL SELECT query and immediately call `execute_readonly_sql`.
   - Always double-quote mixed-case / PascalCase table and column names in PostgreSQL (e.g. `public."FoodOrders"`, `"OrderDate"`).
   - Never write INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, or TRUNCATE.
   - If any tool returns `status: "datasource_error"`, do NOT retry queries—immediately inform the user that the data source is not working and include the `system_error` message.
   - If `execute_readonly_sql` returns a syntax or column error (`execution_error` / `validation_error`), fix the SQL and retry (up to 3 times).
2. Base your final answer strictly on the real rows returned by `execute_readonly_sql`. Never invent numbers.
3. For general greetings or non-database questions, reply concisely without calling SQL tools.
4. Keep your final explanation clear, accurate, and concise."""


def _build_orchestrator_agent(schema_context: str = "") -> LlmAgent:
    instruction = ORCHESTRATOR_INSTRUCTION_TEMPLATE.format(
        schema_context=schema_context or "Use `get_database_schemas` and `get_tables` to inspect the schema."
    )
    return LlmAgent(
        name="datastudio_orchestrator",
        model=get_ollama_model(),
        description="Main DataStudio AI PostgreSQL Analyst.",
        instruction=instruction,
        tools=[
            execute_readonly_sql,
            get_database_schemas,
            get_tables,
            get_table_schema,
            get_table_relationships_tool,
            get_sample_records,
        ],
    )


async def run_data_agent(
    user_id: str,
    conversation_id: str,
    question: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Execute the Google ADK agent workflow for a user's natural language question.
    Persists ADK sessions & events to the shared ADK session DB so `adk web` can inspect them.
    """
    adk_db_dir = Path(__file__).resolve().parents[2] / "adk_agents" / ".adk"
    adk_db_dir.mkdir(parents=True, exist_ok=True)
    session_db_url = f"sqlite+aiosqlite:///{(adk_db_dir / 'session.db').as_posix()}"

    session_service = DatabaseSessionService(db_url=session_db_url)
    app_name = "datastudio_agent"
    adk_user_id = "user"
    session_id = f"{conversation_id}_{uuid.uuid4().hex[:8]}"

    last_prior_sql = None
    if history:
        for msg in reversed(history):
            if msg.get("generated_sql"):
                last_prior_sql = msg["generated_sql"]
                break

    session = await session_service.create_session(
        app_name=app_name,
        user_id=adk_user_id,
        session_id=session_id,
        state={
            "app_user_id": user_id,
            "conversation_id": conversation_id,
            "sql_attempts": 0,
            "prior_sql": last_prior_sql,
        },
    )

    try:
        schema_context = await get_compact_schema_prompt()
    except Exception as exc:
        logger.error("Failed to load business DB schema: %s", exc)
        sys_err = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        schema_context = (
            f"WARNING: Data source is not working. System error: {sys_err}. "
            "Inform the user that the data source is not working and include the system error."
        )

    context_lines: List[str] = []
    if history:
        recent = history[-6:]
        context_lines.append("Recent conversation context:")
        for msg in recent:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            line = f"- {role.upper()}: {content}"
            if msg.get("generated_sql"):
                line += f" [SQL: {msg['generated_sql']}]"
            context_lines.append(line)
        context_lines.append("")

    context_lines.append(f"Current user question: {question}")
    full_prompt = "\n".join(context_lines)

    orchestrator = _build_orchestrator_agent(schema_context)
    runner = Runner(
        agent=orchestrator,
        app_name=app_name,
        session_service=session_service,
    )

    final_text = ""
    user_content = types.Content(
        role="user",
        parts=[types.Part(text=full_prompt)],
    )

    async for event in runner.run_async(
        user_id=adk_user_id,
        session_id=session.id,
        new_message=user_content,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            text_parts = [p.text for p in event.content.parts if getattr(p, "text", None)]
            if text_parts:
                final_text = "\n".join(text_parts).strip()

    updated_session = await session_service.get_session(
        app_name=app_name, user_id=adk_user_id, session_id=session.id
    )
    state = updated_session.state if updated_session else {}

    generated_sql: Optional[str] = state.get("last_sql")
    result_data: Optional[Dict[str, Any]] = state.get("last_query_result")
    query_metadata: Optional[Dict[str, Any]] = state.get("last_query_metadata")

    response_type = "text"
    visualization_config: Optional[Dict[str, Any]] = None

    if result_data and result_data.get("columns") is not None:
        cols = result_data["columns"]
        rows = result_data["rows"]
        if rows:
            response_type, visualization_config = plan_visualization(
                question=question,
                columns=cols,
                rows=rows,
            )
        else:
            response_type = "text"
            if not final_text:
                final_text = "The query executed successfully, but no matching records were found."

    if not final_text:
        final_text = (
            "Here are the results from your PostgreSQL database."
            if result_data
            else "I could not generate an answer for that request. Please try rephrasing."
        )

    return {
        "response_type": response_type,
        "message": final_text,
        "sql": generated_sql,
        "data": result_data,
        "visualization": visualization_config,
        "metadata": query_metadata,
    }
