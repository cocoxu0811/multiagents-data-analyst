"""LangGraph state definition for the data analyst workflow."""

from __future__ import annotations

from typing import Annotated, Any
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AnalystState(TypedDict, total=False):
    """Shared state flowing through the analyst agent graph.

    Fields are populated incrementally as agents execute.
    """

    messages: Annotated[list[BaseMessage], add_messages]

    user_query: str
    file_path: str

    # SchemaAgent output
    schema_info: dict[str, Any] | None
    table_name: str | None

    # SQLAgent output
    sql_query: str | None
    sql_approved: bool
    query_results: dict[str, Any] | None

    # AnalysisAgent output
    analysis_results: dict[str, Any] | None

    # VizAgent output
    chart_specs: list[dict[str, Any]]

    # ReportAgent output
    report: str | None

    # Orchestration
    current_agent: str
    error: str | None
    retry_count: int
