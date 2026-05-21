export interface SchemaColumn {
  name: string;
  type: string;
  description?: string;
  sample_values?: unknown[];
}

export interface SchemaInfo {
  table_name: string;
  row_count: number;
  columns: SchemaColumn[];
  sample_rows?: Record<string, unknown>[];
  data_summary?: string;
}

export interface UploadResponse {
  session_id: string;
  file_id: string;
  file_name: string;
  schema_preview: SchemaInfo | null;
}

export interface AnalysisEvent {
  event:
    | "agent_start"
    | "agent_end"
    | "sql_preview"
    | "query_results"
    | "chart"
    | "report"
    | "agent_error"
    | "error"
    | "done";
  agent: string | null;
  data: unknown;
}

export interface QueryResultData {
  columns: string[];
  data: Record<string, unknown>[];
  row_count: number;
  truncated?: boolean;
}

export type AgentStatus = "idle" | "running" | "done" | "error";

export interface AgentStep {
  name: string;
  status: AgentStatus;
  data?: unknown;
}

export const AGENT_PIPELINE: string[] = [
  "SchemaAgent",
  "SQLAgent",
  "AnalysisAgent",
  "VizAgent",
  "ReportAgent",
];
