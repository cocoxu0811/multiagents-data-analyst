"""FastAPI routes — REST endpoints and WebSocket for streaming agent execution."""

from __future__ import annotations

import json
import traceback
from typing import Any

from fastapi import APIRouter, UploadFile, WebSocket, WebSocketDisconnect
from langchain_core.messages import HumanMessage

from app.agents.graph import analyst_graph
from app.agents.state import AnalystState
from app.api.schemas import AnalysisResult, SessionInfo, UploadResponse
from app.services.file_service import save_upload
from app.services.session_service import store
from app.tools.db_tools import inspect_schema

router = APIRouter()


# ----- REST endpoints -----

@router.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile):
    """Upload a data file and create an analysis session."""
    try:
        file_id, file_path = await save_upload(file)
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))

    schema_raw = inspect_schema.invoke({"file_path": file_path})
    schema_preview = json.loads(schema_raw)

    session = store.create(
        file_id=file_id,
        file_path=file_path,
        file_name=file.filename,
    )

    return UploadResponse(
        session_id=session.session_id,
        file_id=file_id,
        file_name=file.filename or "unknown",
        schema_preview=schema_preview,
    )


@router.get("/sessions", response_model=list[SessionInfo])
async def list_sessions():
    return store.list_sessions()


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    session = store.get(session_id)
    if not session:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id": session.session_id,
        "file_name": session.file_name,
        "created_at": session.created_at,
        "history": session.history,
    }


# ----- WebSocket streaming endpoint -----

@router.websocket("/ws/analyze/{session_id}")
async def analyze_ws(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for streaming multi-agent analysis.

    Client sends: {"query": "...", "sql_approved": true/false, "sql_override": "..."}
    Server streams: {"event": "...", "agent": "...", "data": ...}
    """
    await websocket.accept()
    session = store.get(session_id)

    if not session or not session.file_path:
        await websocket.send_json({"event": "error", "data": "Invalid session or no file uploaded"})
        await websocket.close()
        return

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            query = msg.get("query", "")

            if not query:
                await websocket.send_json({"event": "error", "data": "Empty query"})
                continue

            await _run_analysis_pipeline(websocket, session.file_path, query, session_id)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"event": "error", "data": str(e)})
        except Exception:
            pass


async def _run_analysis_pipeline(
    websocket: WebSocket,
    file_path: str,
    query: str,
    session_id: str,
) -> None:
    """Execute the full agent pipeline, streaming events over WebSocket."""

    initial_state: AnalystState = {
        "messages": [HumanMessage(content=query)],
        "user_query": query,
        "file_path": file_path,
        "schema_info": None,
        "table_name": None,
        "sql_query": None,
        "sql_approved": True,  # auto-approve for now; HITL added in Phase 3
        "query_results": None,
        "analysis_results": None,
        "chart_specs": [],
        "report": None,
        "current_agent": "",
        "error": None,
        "retry_count": 0,
    }

    agent_names = {
        "schema_analysis": "SchemaAgent",
        "sql_generation": "SQLAgent",
        "sql_execution": "SQLAgent",
        "analysis": "AnalysisAgent",
        "visualization": "VizAgent",
        "report": "ReportAgent",
    }

    try:
        async for event in analyst_graph.astream(initial_state, stream_mode="updates"):
            for node_name, node_output in event.items():
                display_name = agent_names.get(node_name, node_name)

                await websocket.send_json({
                    "event": "agent_start",
                    "agent": display_name,
                    "data": {"node": node_name},
                })

                if node_name == "sql_generation" and node_output.get("sql_query"):
                    await websocket.send_json({
                        "event": "sql_preview",
                        "agent": "SQLAgent",
                        "data": {"sql": node_output["sql_query"]},
                    })

                if node_name == "sql_execution" and node_output.get("query_results"):
                    results = node_output["query_results"]
                    preview = {
                        "columns": results.get("columns", []),
                        "data": results.get("data", [])[:20],
                        "row_count": results.get("row_count", 0),
                    }
                    await websocket.send_json({
                        "event": "query_results",
                        "agent": "SQLAgent",
                        "data": preview,
                    })

                if node_name == "visualization" and node_output.get("chart_specs"):
                    for i, spec in enumerate(node_output["chart_specs"]):
                        await websocket.send_json({
                            "event": "chart",
                            "agent": "VizAgent",
                            "data": spec,
                        })

                if node_name == "report" and node_output.get("report"):
                    await websocket.send_json({
                        "event": "report",
                        "agent": "ReportAgent",
                        "data": {"markdown": node_output["report"]},
                    })

                if node_output.get("error"):
                    await websocket.send_json({
                        "event": "agent_error",
                        "agent": display_name,
                        "data": {"error": node_output["error"]},
                    })

                await websocket.send_json({
                    "event": "agent_end",
                    "agent": display_name,
                    "data": {"node": node_name},
                })

        # Collect final state for history
        await websocket.send_json({"event": "done", "agent": None, "data": None})

        store.add_history(session_id, {"query": query, "status": "completed"})

    except Exception as e:
        tb = traceback.format_exc()
        await websocket.send_json({
            "event": "error",
            "agent": None,
            "data": {"message": str(e), "traceback": tb},
        })
        store.add_history(session_id, {"query": query, "status": "error", "error": str(e)})


# ----- REST fallback for non-WebSocket clients -----

@router.post("/analyze", response_model=AnalysisResult)
async def analyze_sync(session_id: str, query: str):
    """Synchronous analysis endpoint (no streaming, for testing)."""
    session = store.get(session_id)
    if not session or not session.file_path:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Session not found")

    initial_state: AnalystState = {
        "messages": [HumanMessage(content=query)],
        "user_query": query,
        "file_path": session.file_path,
        "schema_info": None,
        "table_name": None,
        "sql_query": None,
        "sql_approved": True,
        "query_results": None,
        "analysis_results": None,
        "chart_specs": [],
        "report": None,
        "current_agent": "",
        "error": None,
        "retry_count": 0,
    }

    final_state = await analyst_graph.ainvoke(initial_state)

    store.add_history(session_id, {"query": query, "status": "completed"})

    return AnalysisResult(
        session_id=session_id,
        query=query,
        sql_query=final_state.get("sql_query"),
        query_results=final_state.get("query_results"),
        analysis_results=final_state.get("analysis_results"),
        chart_specs=final_state.get("chart_specs", []),
        report=final_state.get("report"),
        error=final_state.get("error"),
    )
