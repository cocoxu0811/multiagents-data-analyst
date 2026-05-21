"""SQLAgent — generates and executes SQL queries with human-in-the-loop approval."""

from __future__ import annotations

import json
import re

from langchain_core.messages import AIMessage

from app.agents.llm import get_llm
from app.agents.state import AnalystState
from app.tools.db_tools import execute_sql

SYSTEM_PROMPT = """\
You are a DuckDB SQL generator. Output ONLY a single SELECT statement. No explanation, no markdown, no thinking, no code fences.

Rules:
- ONLY SELECT statements. Never use DROP, DELETE, UPDATE, INSERT, ALTER, CREATE, TRUNCATE.
- Use double quotes around table names: SELECT * FROM "my_table"
- Handle NULLs properly.
- Add LIMIT 500 at the end.
- Use readable column aliases.
"""


def _clean_llm_sql(raw: str) -> str:
    """Strip <think> tags, code fences, and other noise from LLM output."""
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)

    if "```" in text:
        blocks = re.findall(r"```(?:sql)?\s*\n?(.*?)```", text, re.DOTALL)
        if blocks:
            text = blocks[0]
        else:
            text = re.sub(r"```\w*", "", text)

    text = text.strip().strip("`").strip()

    lines = text.split("\n")
    sql_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("--") and not stripped.startswith("#"):
            sql_lines.append(line)
    text = "\n".join(sql_lines).strip()

    select_match = re.search(r"(SELECT\b.*)", text, re.DOTALL | re.IGNORECASE)
    if select_match:
        text = select_match.group(1)

    return text.rstrip(";").strip()


async def generate_sql(state: AnalystState) -> dict:
    """Generate SQL with a single LLM call."""
    llm = get_llm()
    schema_info = state.get("schema_info", {})
    user_query = state["user_query"]
    table_name = state.get("table_name", "data")
    error = state.get("error")

    error_context = ""
    if error:
        error_context = f"\n\nPrevious SQL error: {error}\nFix the query."

    columns_desc = ""
    if isinstance(schema_info, dict) and "columns" in schema_info:
        cols = schema_info["columns"]
        columns_desc = ", ".join(
            f'"{c["name"]}" ({c.get("type", "unknown")})' for c in cols[:30]
        )

    prompt = f"""Table: "{table_name}"
Columns: {columns_desc}
Row count: {schema_info.get("row_count", "unknown")}

Question: {user_query}{error_context}

Write the SELECT query:"""

    response = await llm.ainvoke([("system", SYSTEM_PROMPT), ("user", prompt)])

    sql = _clean_llm_sql(response.content)

    if not sql.upper().startswith("SELECT"):
        sql = f'SELECT * FROM "{table_name}" LIMIT 100'

    return {
        "sql_query": sql,
        "sql_approved": False,
        "current_agent": "sql_agent",
        "error": None,
        "messages": [AIMessage(content=f"[SQLAgent] 生成 SQL:\n```sql\n{sql}\n```")],
    }


async def execute_approved_sql(state: AnalystState) -> dict:
    """Execute the SQL query directly (no LLM needed)."""
    file_path = state["file_path"]
    sql = state.get("sql_query", "")

    if not sql:
        return {
            "error": "No SQL query to execute",
            "retry_count": state.get("retry_count", 0) + 1,
            "current_agent": "sql_agent",
            "messages": [AIMessage(content="[SQLAgent] 没有可执行的 SQL。")],
        }

    result_str = execute_sql.invoke({"file_path": file_path, "sql": sql})
    result = json.loads(result_str)

    if "error" in result:
        retry_count = state.get("retry_count", 0) + 1
        return {
            "error": result["error"],
            "retry_count": retry_count,
            "current_agent": "sql_agent",
            "messages": [AIMessage(content=f"[SQLAgent] SQL 执行出错: {result['error']}")],
        }

    return {
        "query_results": result,
        "error": None,
        "current_agent": "sql_agent",
        "messages": [
            AIMessage(content=f"[SQLAgent] 查询成功，返回 {result.get('row_count', 0)} 行数据。")
        ],
    }
