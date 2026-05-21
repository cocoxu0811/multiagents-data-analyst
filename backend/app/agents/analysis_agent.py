"""AnalysisAgent — performs statistical analysis on query results."""

from __future__ import annotations

import json

from langchain_core.messages import AIMessage

from app.agents.llm import get_llm
from app.agents.state import AnalystState
from app.tools.analysis_tools import (
    anomaly_detection,
    correlation_analysis,
    descriptive_stats,
    trend_analysis,
)


async def run_analysis_agent(state: AnalystState) -> dict:
    """Run analysis tools directly, then use one LLM call to interpret."""
    query_results = state.get("query_results")
    user_query = state.get("user_query", "")

    if not query_results or "error" in query_results:
        return {
            "analysis_results": None,
            "current_agent": "analysis_agent",
            "messages": [AIMessage(content="[AnalysisAgent] 没有可分析的数据。")],
        }

    data_json = json.dumps(query_results, ensure_ascii=False, default=str)
    columns = query_results.get("columns", [])
    data = query_results.get("data", [])

    results = {}

    # 1. Always run descriptive stats
    try:
        stats_raw = descriptive_stats.invoke({"data_json": data_json})
        results["descriptive_stats"] = json.loads(stats_raw)
    except Exception:
        pass

    # 2. Detect time columns and run trend analysis
    time_keywords = ["date", "time", "year", "month", "day", "week", "ts", "timestamp", "日期", "时间", "年", "月"]
    numeric_cols = []
    time_col = None

    for col in columns:
        sample_vals = [row.get(col) for row in data[:5] if row.get(col) is not None]
        if sample_vals and all(isinstance(v, (int, float)) for v in sample_vals):
            numeric_cols.append(col)
        if any(kw in col.lower() for kw in time_keywords):
            time_col = col

    if time_col and numeric_cols:
        try:
            trend_raw = trend_analysis.invoke({
                "data_json": data_json,
                "time_column": time_col,
                "value_column": numeric_cols[0],
            })
            results["trend"] = json.loads(trend_raw)
        except Exception:
            pass

    # 3. Correlation if multiple numeric columns
    if len(numeric_cols) >= 2:
        try:
            corr_raw = correlation_analysis.invoke({
                "data_json": data_json,
                "columns": ",".join(numeric_cols[:4]),
            })
            results["correlation"] = json.loads(corr_raw)
        except Exception:
            pass

    # 4. Anomaly detection on first numeric column
    if numeric_cols:
        try:
            anomaly_raw = anomaly_detection.invoke({
                "data_json": data_json,
                "value_column": numeric_cols[0],
            })
            results["anomalies"] = json.loads(anomaly_raw)
        except Exception:
            pass

    # 5. One LLM call to interpret
    llm = get_llm()
    interpret_prompt = (
        f"用户问题: {user_query}\n\n"
        f"以下是统计分析结果:\n{json.dumps(results, ensure_ascii=False, default=str)[:3000]}\n\n"
        f"请总结 3-5 个关键发现，用中文回答，使用具体数字。"
    )
    response = await llm.ainvoke([("user", interpret_prompt)])

    import re
    findings = re.sub(r"<think>.*?</think>", "", response.content, flags=re.DOTALL).strip()
    results["key_findings"] = findings

    return {
        "analysis_results": results,
        "current_agent": "analysis_agent",
        "messages": [AIMessage(content=f"[AnalysisAgent] 分析完成。\n{findings}")],
    }
