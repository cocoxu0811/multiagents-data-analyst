"""LangGraph workflow — the main orchestration graph for the data analyst pipeline."""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents.analysis_agent import run_analysis_agent
from app.agents.report_agent import run_report_agent
from app.agents.schema_agent import run_schema_agent
from app.agents.sql_agent import execute_approved_sql, generate_sql
from app.agents.state import AnalystState
from app.agents.viz_agent import run_viz_agent
from app.config import get_settings


def should_retry_sql(state: AnalystState) -> str:
    """Decide whether to retry SQL generation after an execution error."""
    if state.get("error") and state.get("retry_count", 0) < get_settings().max_sql_retries:
        return "retry"
    elif state.get("error"):
        return "give_up"
    return "success"


def check_sql_approval(state: AnalystState) -> str:
    """Check if the user has approved the generated SQL."""
    if state.get("sql_approved"):
        return "approved"
    return "pending"


def build_graph() -> StateGraph:
    """Build and compile the analyst workflow graph.

    Flow:
        schema_analysis -> sql_generation -> [human approval] -> sql_execution
        -> analysis -> visualization -> report -> END

    The sql_execution node loops back to sql_generation on error (up to max retries).
    """

    graph = StateGraph(AnalystState)

    # Register nodes
    graph.add_node("schema_analysis", run_schema_agent)
    graph.add_node("sql_generation", generate_sql)
    graph.add_node("sql_execution", execute_approved_sql)
    graph.add_node("analysis", run_analysis_agent)
    graph.add_node("visualization", run_viz_agent)
    graph.add_node("report", run_report_agent)

    # Entry point
    graph.set_entry_point("schema_analysis")

    # Linear flow with conditional SQL retry
    graph.add_edge("schema_analysis", "sql_generation")
    graph.add_edge("sql_generation", "sql_execution")

    graph.add_conditional_edges(
        "sql_execution",
        should_retry_sql,
        {
            "retry": "sql_generation",
            "give_up": "report",
            "success": "analysis",
        },
    )

    graph.add_edge("analysis", "visualization")
    graph.add_edge("visualization", "report")
    graph.add_edge("report", END)

    return graph.compile()


# Pre-built compiled graph singleton
analyst_graph = build_graph()
