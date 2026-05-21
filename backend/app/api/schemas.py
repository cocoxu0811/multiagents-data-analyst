"""Pydantic request / response models for the API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


# --- Requests ---

class AnalyzeRequest(BaseModel):
    session_id: str
    query: str
    sql_override: str | None = None


class SQLApprovalRequest(BaseModel):
    session_id: str
    approved: bool
    modified_sql: str | None = None


# --- Responses ---

class UploadResponse(BaseModel):
    session_id: str
    file_id: str
    file_name: str
    schema_preview: dict[str, Any] | None = None


class AnalysisEvent(BaseModel):
    """A single streaming event pushed over WebSocket."""
    event: str  # agent_start, agent_end, sql_preview, chart, report, error, done
    agent: str | None = None
    data: Any = None


class SessionInfo(BaseModel):
    session_id: str
    file_name: str | None
    created_at: str
    query_count: int


class AnalysisResult(BaseModel):
    session_id: str
    query: str
    sql_query: str | None = None
    query_results: dict[str, Any] | None = None
    analysis_results: dict[str, Any] | None = None
    chart_specs: list[dict[str, Any]] = []
    report: str | None = None
    error: str | None = None
