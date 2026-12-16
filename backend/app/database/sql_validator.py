"""SQL AST validation using sqlglot to enforce strict read-only PostgreSQL queries."""

import logging
from typing import Optional

import sqlglot
from sqlglot import exp

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

FORBIDDEN_EXPRESSION_TYPES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.Set,
    exp.Grant,
    exp.Revoke,
    exp.Copy,
    exp.Lock,
    exp.TruncateTable,
    exp.Into,
    exp.Merge,
)

FORBIDDEN_SCHEMAS = {
    "pg_catalog",
    "information_schema",
    "pg_toast",
    settings.APP_DB_SCHEMA.lower(),
}


class SQLValidationError(ValueError):
    """Raised when generated or user SQL fails security validation."""


def validate_and_prepare_sql(
    sql: str,
    max_rows: Optional[int] = None,
    identifier_map: Optional[dict[str, str]] = None,
) -> str:
    """
    Parse SQL with sqlglot (PostgreSQL dialect), enforce read-only SELECT rules,
    block internal/system schemas, and ensure a safe LIMIT is applied.
    """
    if not sql or not sql.strip():
        raise SQLValidationError("SQL query is empty.")

    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise SQLValidationError("SQL query is empty.")

    try:
        parsed_list = sqlglot.parse(cleaned, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise SQLValidationError(f"Invalid PostgreSQL syntax: {exc}") from exc

    if len(parsed_list) != 1 or parsed_list[0] is None:
        raise SQLValidationError("Only a single SQL statement is allowed.")

    tree = parsed_list[0]

    # Root must be SELECT or set operation (UNION / INTERSECT / EXCEPT)
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise SQLValidationError(
            f"Only SELECT queries are permitted (got {type(tree).__name__})."
        )

    # Walk entire AST for forbidden operations
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_EXPRESSION_TYPES):
            raise SQLValidationError(
                f"Forbidden SQL operation detected: {type(node).__name__}."
            )

        # Check table schema references & auto-quote mixed-case identifiers
        if isinstance(node, exp.Table):
            schema_name = (node.db or "").lower().strip('"')
            table_name = (node.name or "").lower().strip('"')

            if schema_name in FORBIDDEN_SCHEMAS:
                raise SQLValidationError(
                    f"Access to schema '{schema_name}' is not permitted."
                )
            if schema_name and schema_name not in {
                s.lower() for s in settings.allowed_schemas_list
            }:
                raise SQLValidationError(
                    f"Schema '{schema_name}' is not in the allowed business schemas."
                )
            if table_name.startswith("pg_"):
                raise SQLValidationError(
                    f"Access to system table '{table_name}' is not permitted."
                )
            if identifier_map and isinstance(node.this, exp.Identifier):
                exact = identifier_map.get(node.this.name.lower())
                if exact:
                    node.this.set("this", exact)
                    node.this.set("quoted", True)

        if identifier_map and isinstance(node, exp.Column) and isinstance(node.this, exp.Identifier):
            exact = identifier_map.get(node.this.name.lower())
            if exact:
                node.this.set("this", exact)
                node.this.set("quoted", True)

    # Enforce maximum row limit on outer query
    row_cap = max_rows or settings.MAX_QUERY_ROWS
    if isinstance(tree, exp.Select):
        existing_limit = tree.args.get("limit")
        if existing_limit is None:
            tree.set("limit", exp.Limit(expression=exp.Literal.number(row_cap)))
        else:
            limit_expr = existing_limit.expression
            if isinstance(limit_expr, exp.Literal) and limit_expr.is_int:
                if int(limit_expr.this) > row_cap:
                    existing_limit.set("expression", exp.Literal.number(row_cap))
    else:
        # For UNION/INTERSECT/EXCEPT, wrap or check outer limit
        existing_limit = tree.args.get("limit")
        if existing_limit is None:
            tree.set("limit", exp.Limit(expression=exp.Literal.number(row_cap)))

    return tree.sql(dialect="postgres")
