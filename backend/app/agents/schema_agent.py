"""SchemaAgent — inspects uploaded data and produces a semantic data dictionary."""

from __future__ import annotations

import json
import re

from langchain_core.messages import AIMessage

from app.agents.llm import get_llm
from app.agents.state import AnalystState
from app.tools.db_tools import get_or_create_connection, inspect_schema


def _strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


async def run_schema_agent(state: AnalystState) -> dict:
    """Directly inspect the schema (no LLM needed) and summarize with one LLM call."""
    file_path = state["file_path"]
    user_query = state.get("user_query", "")

    schema_raw = inspect_schema.invoke({"file_path": file_path})
    schema_info = json.loads(schema_raw)

    _, table_name = get_or_create_connection(file_path)

    llm = get_llm()
    summary_prompt = (
        f"以下是一个数据集的 schema 信息:\n{schema_raw[:3000]}\n\n"
        f"用户的问题是: {user_query}\n\n"
        f"请用一段话简要描述这个数据集包含什么内容、有哪些关键字段。用中文回答，不要用 think 标签。"
    )
    response = await llm.ainvoke([("user", summary_prompt)])
    schema_info["data_summary"] = _strip_think(response.content)

    return {
        "schema_info": schema_info,
        "table_name": table_name,
        "current_agent": "schema_agent",
        "messages": [AIMessage(content=f"[SchemaAgent] 数据解析完成。\n{schema_info['data_summary']}")],
    }
