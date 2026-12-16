"""Backend unit and integration tests for SQL validation, visualization planning, auth, DB, and ADK."""

import pytest
from app.agents.visualization_agent import plan_visualization
from app.database.sql_validator import SQLValidationError, validate_and_prepare_sql


def test_sql_validator_allows_select_and_adds_limit():
    sql = "SELECT customer_id, full_name FROM public.customers"
    validated = validate_and_prepare_sql(sql, max_rows=500)
    assert "SELECT" in validated.upper()
    assert "LIMIT 500" in validated.upper()


def test_sql_validator_caps_excessive_limit():
    sql = "SELECT * FROM public.orders LIMIT 50000"
    validated = validate_and_prepare_sql(sql, max_rows=1000)
    assert "LIMIT 1000" in validated.upper()


def test_sql_validator_allows_cte_and_joins():
    sql = """
    WITH regional_sales AS (
        SELECT r.region_name, SUM(o.total_amount) AS revenue
        FROM public.orders o
        JOIN public.customers c ON c.customer_id = o.customer_id
        JOIN public.regions r ON r.region_id = c.region_id
        GROUP BY r.region_name
    )
    SELECT * FROM regional_sales ORDER BY revenue DESC
    """
    validated = validate_and_prepare_sql(sql)
    assert "WITH" in validated.upper()
    assert "LIMIT 1000" in validated.upper()


@pytest.mark.parametrize(
    "bad_sql",
    [
        "INSERT INTO public.regions (region_name, country) VALUES ('X', 'Y')",
        "UPDATE public.customers SET segment = 'Enterprise'",
        "DELETE FROM public.orders",
        "DROP TABLE public.customers",
        "ALTER TABLE public.orders ADD COLUMN foo TEXT",
        "TRUNCATE TABLE public.payments",
        "SELECT * FROM public.customers; DROP TABLE public.orders;",
        "SELECT * FROM datastudio_app.users",
        "SELECT * FROM pg_catalog.pg_tables",
        "SELECT * FROM information_schema.tables",
    ],
)
def test_sql_validator_rejects_unsafe_queries(bad_sql: str):
    with pytest.raises(SQLValidationError):
        validate_and_prepare_sql(bad_sql)


def test_visualization_planner_kpi():
    rtype, viz = plan_visualization("How many orders are available?", ["total_orders"], [[140]])
    assert rtype == "metric"
    assert viz is not None
    assert viz["type"] == "kpi"
    assert viz["value_key"] == "total_orders"


def test_visualization_planner_line_for_time_series():
    rtype, viz = plan_visualization(
        "Show total sales by month",
        ["month", "total_sales"],
        [["2025-01", 12000], ["2025-02", 18000], ["2025-03", 22000]],
    )
    assert rtype == "chart"
    assert viz is not None
    assert viz["type"] == "line"
    assert viz["x_axis"] == "month"
    assert viz["y_axis"] == "total_sales"


def test_visualization_planner_respects_explicit_pie():
    rtype, viz = plan_visualization(
        "Show orders by status as a pie chart",
        ["status", "count"],
        [["completed", 80], ["processing", 30], ["shipped", 20]],
    )
    assert rtype == "chart"
    assert viz is not None
    assert viz["type"] == "pie"


@pytest.mark.asyncio
async def test_tools_report_datasource_not_working_on_connection_error(monkeypatch):
    from types import SimpleNamespace
    import asyncpg
    from app.agents import agent_tools

    async def broken_list_schemas(*args, **kwargs):
        raise asyncpg.InvalidCatalogNameError('database "WrongDB" does not exist')

    async def broken_execute(*args, **kwargs):
        raise ConnectionRefusedError("Connection refused")

    monkeypatch.setattr(agent_tools, "list_schemas", broken_list_schemas)
    monkeypatch.setattr(agent_tools, "list_tables", broken_list_schemas)
    monkeypatch.setattr(agent_tools, "get_table_columns", broken_list_schemas)
    monkeypatch.setattr(agent_tools, "get_table_relationships", broken_list_schemas)
    monkeypatch.setattr(agent_tools, "execute_readonly_query", broken_execute)

    ctx = SimpleNamespace(state={})
    for res in [
        await agent_tools.get_database_schemas(),
        await agent_tools.get_tables("public"),
        await agent_tools.get_table_schema("orders"),
        await agent_tools.get_table_relationships_tool("orders"),
        await agent_tools.get_sample_records("orders"),
        await agent_tools.execute_readonly_sql("SELECT 1", ctx),
    ]:
        assert res["status"] == "datasource_error"
        assert "data source is not working" in res["error"].lower()
        assert res.get("system_error")
