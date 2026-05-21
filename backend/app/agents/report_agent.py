"""ReportAgent — synthesizes all findings into a structured Markdown report."""

from __future__ import annotations

import json

from langchain_core.messages import AIMessage

from app.agents.llm import get_llm
from app.agents.state import AnalystState

SYSTEM_PROMPT = """\
You are a senior data analyst writing a report. Given the schema info, SQL query,
query results, statistical analysis, and chart descriptions, produce a clear,
professional Markdown report.

Structure:
## Executive Summary
(2-3 sentence overview of key findings)

## Data Overview
(Dataset description, schema summary)

## Analysis
(Detailed findings with supporting numbers)

## Key Insights
(Bullet points of the most important discoveries)

## Recommendations
(Actionable next steps based on the data)

Rules:
- Use specific numbers from the data, not vague statements.
- Reference the charts by their titles when relevant.
- Always respond in the same language as the user's query.
- Keep it concise but thorough.
"""


async def run_report_agent(state: AnalystState) -> dict:
    """Generate the final analysis report."""
    llm = get_llm(temperature=0.3)

    schema_info = state.get("schema_info") or {}
    sql_query = state.get("sql_query") or "N/A"
    query_results = state.get("query_results") or {}
    analysis_results = state.get("analysis_results") or {}
    chart_specs = state.get("chart_specs") or []
    user_query = state.get("user_query") or ""
    error = state.get("error")

    chart_titles = []
    for spec in chart_specs:
        title = spec.get("title", {}) if isinstance(spec, dict) else {}
        if isinstance(title, dict):
            chart_titles.append(title.get("text", "Untitled Chart"))
        elif isinstance(title, str):
            chart_titles.append(title)

    row_preview = query_results.get("data", [])[:5] if isinstance(query_results, dict) else []
    row_count = query_results.get("row_count", 0) if isinstance(query_results, dict) else 0

    error_section = f"\n\nErrors encountered: {error}" if error else ""

    prompt = f"""User Question: {user_query}

Data Schema: {json.dumps(schema_info, ensure_ascii=False, default=str)[:2000]}

SQL Query Used:
```sql
{sql_query}
```

Query Results ({row_count} rows, showing first 5):
{json.dumps(row_preview, ensure_ascii=False, default=str)[:2000]}

Statistical Analysis:
{json.dumps(analysis_results, ensure_ascii=False, default=str)[:2000]}

Charts Generated: {', '.join(chart_titles) if chart_titles else 'None'}{error_section}

Write the analysis report now. Use Chinese."""

    response = await llm.ainvoke([("system", SYSTEM_PROMPT), ("user", prompt)])
    report = response.content
    report = __import__("re").sub(r"<think>.*?</think>", "", report, flags=__import__("re").DOTALL).strip()

    return {
        "report": report,
        "current_agent": "report_agent",
        "messages": [AIMessage(content=f"[ReportAgent] Report generated.\n{report}")],
    }
