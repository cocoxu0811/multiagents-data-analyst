"""VizAgent — generates ECharts visualization specs."""

from __future__ import annotations

import json

from langchain_core.messages import AIMessage

from app.agents.llm import get_llm
from app.agents.state import AnalystState
from app.tools.viz_tools import generate_echart_option, recommend_chart_type


async def run_viz_agent(state: AnalystState) -> dict:
    """Directly call viz tools, no LLM loop needed."""
    query_results = state.get("query_results")
    analysis_results = state.get("analysis_results")
    user_query = state.get("user_query", "")

    if not query_results:
        return {
            "chart_specs": [],
            "current_agent": "viz_agent",
            "messages": [AIMessage(content="[VizAgent] 没有数据可供可视化。")],
        }

    data_json = json.dumps(query_results, ensure_ascii=False, default=str)
    analysis_context = user_query

    # 1. Get recommendations
    try:
        recs_raw = recommend_chart_type.invoke({
            "data_json": data_json,
            "analysis_context": analysis_context,
        })
        recommendations = json.loads(recs_raw)
    except Exception:
        recommendations = []

    # 2. Generate top 2 chart specs
    chart_specs = []
    for rec in recommendations[:2]:
        chart_type = rec.get("type", "bar")
        x_field = rec.get("x") or rec.get("category", "")
        y_field = rec.get("y") or rec.get("value", "")

        if not x_field or not y_field:
            cols = query_results.get("columns", [])
            if len(cols) >= 2:
                x_field = x_field or cols[0]
                y_field = y_field or cols[1]
            else:
                continue

        title = rec.get("reason", f"{y_field} by {x_field}")

        try:
            spec_raw = generate_echart_option.invoke({
                "data_json": data_json,
                "chart_type": chart_type,
                "x_field": x_field,
                "y_field": y_field,
                "title": title,
            })
            spec = json.loads(spec_raw)
            if "series" in spec:
                chart_specs.append(spec)
        except Exception:
            continue

    return {
        "chart_specs": chart_specs,
        "current_agent": "viz_agent",
        "messages": [AIMessage(content=f"[VizAgent] 生成了 {len(chart_specs)} 个图表。")],
    }
