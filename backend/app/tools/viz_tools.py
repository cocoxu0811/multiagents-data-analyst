"""Visualization tools that generate ECharts option JSON specs."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool


@tool
def recommend_chart_type(data_json: str, analysis_context: str) -> str:
    """Recommend appropriate chart types based on data shape and analysis context.

    Args:
        data_json: JSON string of query results with 'columns' and 'data' keys.
        analysis_context: Description of what the analysis is about.
    """
    payload = json.loads(data_json)
    columns = payload.get("columns", [])
    data = payload.get("data", [])
    row_count = len(data)

    recommendations = []

    if row_count <= 1:
        recommendations.append({"type": "indicator", "reason": "Single value — use KPI card"})
        return json.dumps(recommendations, ensure_ascii=False)

    numeric_cols = []
    categorical_cols = []
    for col in columns:
        sample_vals = [row.get(col) for row in data[:10] if row.get(col) is not None]
        if sample_vals and all(isinstance(v, (int, float)) for v in sample_vals):
            numeric_cols.append(col)
        else:
            categorical_cols.append(col)

    if categorical_cols and numeric_cols:
        if row_count <= 10:
            recommendations.append({"type": "bar", "x": categorical_cols[0], "y": numeric_cols[0], "reason": "Few categories — bar chart is clear"})
            recommendations.append({"type": "pie", "category": categorical_cols[0], "value": numeric_cols[0], "reason": "Show proportions"})
        else:
            recommendations.append({"type": "bar", "x": categorical_cols[0], "y": numeric_cols[0], "reason": "Category comparison"})

    if len(numeric_cols) >= 2:
        recommendations.append({"type": "scatter", "x": numeric_cols[0], "y": numeric_cols[1], "reason": "Show correlation between two metrics"})

    time_keywords = ["date", "time", "year", "month", "day", "week", "quarter", "ts", "timestamp"]
    time_col = next((c for c in columns if any(kw in c.lower() for kw in time_keywords)), None)
    if time_col and numeric_cols:
        value_col = [c for c in numeric_cols if c != time_col]
        if value_col:
            recommendations.append({"type": "line", "x": time_col, "y": value_col[0], "reason": "Time series trend"})

    if not recommendations:
        recommendations.append({"type": "bar", "x": columns[0], "y": columns[1] if len(columns) > 1 else columns[0], "reason": "Default visualization"})

    return json.dumps(recommendations, ensure_ascii=False)


@tool
def generate_echart_option(
    data_json: str,
    chart_type: str,
    x_field: str,
    y_field: str,
    title: str = "",
) -> str:
    """Generate an ECharts option JSON spec for the given chart type and data.

    Args:
        data_json: JSON string of query results.
        chart_type: One of 'bar', 'line', 'pie', 'scatter'.
        x_field: Field name for X axis / category.
        y_field: Field name for Y axis / value.
        title: Chart title.
    """
    payload = json.loads(data_json)
    data = payload.get("data", [])

    x_values = [row.get(x_field, "") for row in data]
    y_values = [row.get(y_field, 0) for row in data]

    option: dict[str, Any] = {
        "title": {"text": title, "left": "center"},
        "tooltip": {"trigger": "axis" if chart_type != "pie" else "item"},
        "grid": {"left": "3%", "right": "4%", "bottom": "3%", "containLabel": True},
    }

    if chart_type == "bar":
        option["xAxis"] = {"type": "category", "data": [str(v) for v in x_values]}
        option["yAxis"] = {"type": "value"}
        option["series"] = [{"type": "bar", "data": y_values, "itemStyle": {"borderRadius": [4, 4, 0, 0]}}]

    elif chart_type == "line":
        option["xAxis"] = {"type": "category", "data": [str(v) for v in x_values]}
        option["yAxis"] = {"type": "value"}
        option["series"] = [{"type": "line", "data": y_values, "smooth": True, "areaStyle": {"opacity": 0.15}}]

    elif chart_type == "pie":
        pie_data = [{"name": str(x), "value": y} for x, y in zip(x_values, y_values)]
        option["series"] = [{
            "type": "pie",
            "radius": ["40%", "70%"],
            "data": pie_data,
            "emphasis": {"itemStyle": {"shadowBlur": 10, "shadowOffsetX": 0, "shadowColor": "rgba(0, 0, 0, 0.5)"}},
        }]
        option["legend"] = {"orient": "vertical", "left": "left"}
        option.pop("grid", None)

    elif chart_type == "scatter":
        scatter_data = list(zip(x_values, y_values))
        option["xAxis"] = {"type": "value", "name": x_field}
        option["yAxis"] = {"type": "value", "name": y_field}
        option["series"] = [{"type": "scatter", "data": scatter_data, "symbolSize": 8}]

    else:
        return json.dumps({"error": f"Unsupported chart type: {chart_type}"})

    return json.dumps(option, ensure_ascii=False, default=str)
