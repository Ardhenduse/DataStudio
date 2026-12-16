"""Visualization Agent: dynamically selects the best presentation format for query results."""

import re
from typing import Any, Dict, List, Optional, Tuple


def _is_numeric(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _is_date_like_name(col_name: str) -> bool:
    lower = col_name.lower()
    return any(
        kw in lower
        for kw in ("date", "month", "year", "week", "day", "time", "quarter", "period")
    )


def _detect_explicit_chart_type(question: str) -> Optional[str]:
    q = question.lower()
    if "donut" in q or "doughnut" in q:
        return "donut"
    if "pie chart" in q or "pie" in q and "piece" not in q:
        return "pie"
    if "horizontal bar" in q:
        return "horizontal_bar"
    if "bar chart" in q or "bar graph" in q:
        return "bar"
    if "line chart" in q or "line graph" in q or "trend" in q:
        return "line"
    if "area chart" in q:
        return "area"
    if "scatter" in q:
        return "scatter"
    if "table" in q and "chart" not in q:
        return "table"
    if "kpi" in q or "metric" in q:
        return "kpi"
    return None


def _classify_columns(
    columns: List[str], rows: List[List[Any]]
) -> Tuple[List[str], List[str]]:
    numeric_cols: List[str] = []
    categorical_cols: List[str] = []

    for idx, col in enumerate(columns):
        sample_vals = [r[idx] for r in rows[:20] if idx < len(r) and r[idx] is not None]
        if sample_vals and all(_is_numeric(v) for v in sample_vals):
            # Treat ID columns as categorical, not metrics
            if col.lower() == "id" or col.lower().endswith("_id"):
                categorical_cols.append(col)
            else:
                numeric_cols.append(col)
        else:
            categorical_cols.append(col)

    return categorical_cols, numeric_cols


def plan_visualization(
    question: str,
    columns: List[str],
    rows: List[List[Any]],
    title_hint: Optional[str] = None,
) -> Tuple[str, Optional[Dict[str, Any]]]:
    """
    Determine (response_type, visualization_config) from the user's question and dataset.
    Returns:
      - response_type: 'text' | 'table' | 'chart' | 'metric' | 'mixed'
      - visualization_config: dict or None
    """
    if not columns or not rows:
        return "text", None

    explicit = _detect_explicit_chart_type(question)
    categorical_cols, numeric_cols = _classify_columns(columns, rows)
    row_count = len(rows)
    title = title_hint or _build_title(question)

    # 1. Single-value KPI / Metric
    if (explicit == "kpi" or (row_count == 1 and len(numeric_cols) == 1 and len(columns) <= 2)) and explicit != "table":
        val_col = numeric_cols[0] if numeric_cols else columns[-1]
        label_col = categorical_cols[0] if categorical_cols else None
        return "metric", {
            "type": "kpi",
            "value_key": val_col,
            "label": str(rows[0][columns.index(label_col)]) if label_col else val_col.replace("_", " ").title(),
            "title": title,
        }

    # 2. Explicit table request or purely non-numeric / wide dataset
    if explicit == "table" or not numeric_cols or len(columns) > 6 or row_count > 50:
        return "table", {
            "type": "table",
            "title": title,
        }

    # 3. Chartable dataset (at least 1 numeric column)
    x_col = categorical_cols[0] if categorical_cols else columns[0]
    y_col = numeric_cols[0]

    # Explicit chart type requested by user
    if explicit in ("pie", "donut", "bar", "horizontal_bar", "line", "area", "scatter"):
        if explicit == "scatter" and len(numeric_cols) >= 2:
            return "chart", {
                "type": "scatter",
                "x_axis": numeric_cols[0],
                "y_axis": numeric_cols[1],
                "title": title,
            }
        return "chart", {
            "type": explicit,
            "x_axis": x_col,
            "y_axis": y_col,
            "series": numeric_cols[:3] if explicit in ("bar", "line", "area") else None,
            "title": title,
        }

    # Automatic chart selection
    q_lower = question.lower()
    if any(kw in q_lower for kw in ("percentage", "share", "proportion", "breakdown by")) and row_count <= 10:
        return "chart", {
            "type": "pie",
            "x_axis": x_col,
            "y_axis": y_col,
            "title": title,
        }

    if _is_date_like_name(x_col) and row_count >= 2:
        return "chart", {
            "type": "line",
            "x_axis": x_col,
            "y_axis": y_col,
            "series": numeric_cols[:3],
            "title": title,
        }

    if row_count <= 25 and len(categorical_cols) >= 1:
        chart_type = "horizontal_bar" if any(kw in q_lower for kw in ("top ", "highest", "ranking")) and row_count >= 5 else "bar"
        return "chart", {
            "type": chart_type,
            "x_axis": x_col,
            "y_axis": y_col,
            "series": numeric_cols[:3],
            "title": title,
        }

    return "table", {"type": "table", "title": title}


def _build_title(question: str) -> str:
    cleaned = re.sub(r"[?!.]+$", "", question.strip())
    if len(cleaned) > 64:
        cleaned = cleaned[:61] + "..."
    return cleaned[0].upper() + cleaned[1:] if cleaned else "Query Results"
