"use client";

import { useCallback, useRef, useState } from "react";
import {
  BarChart3,
  Database,
  FileUp,
  Sparkles,
} from "lucide-react";
import FileUpload from "@/components/FileUpload";
import SchemaPreview from "@/components/SchemaPreview";
import AgentProgress from "@/components/AgentProgress";
import SQLPreview from "@/components/SQLPreview";
import DataTable from "@/components/DataTable";
import ChartRenderer from "@/components/ChartRenderer";
import ReportView from "@/components/ReportView";
import ChatInput from "@/components/ChatInput";
import { AnalysisSocket } from "@/lib/websocket";
import type {
  UploadResponse,
  SchemaInfo,
  AgentStatus,
  QueryResultData,
  AnalysisEvent,
} from "@/lib/types";

export default function Home() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string>("");
  const [schema, setSchema] = useState<SchemaInfo | null>(null);
  const [running, setRunning] = useState(false);
  const [agentStates, setAgentStates] = useState<Record<string, AgentStatus>>({});
  const [sql, setSql] = useState<string | null>(null);
  const [queryResults, setQueryResults] = useState<QueryResultData | null>(null);
  const [charts, setCharts] = useState<Record<string, unknown>[]>([]);
  const [report, setReport] = useState<string | null>(null);
  const [errors, setErrors] = useState<string[]>([]);

  const socketRef = useRef<AnalysisSocket | null>(null);
  const resultsEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    setTimeout(() => resultsEndRef.current?.scrollIntoView({ behavior: "smooth" }), 100);
  };

  const handleUpload = useCallback((res: UploadResponse) => {
    setSessionId(res.session_id);
    setFileName(res.file_name);
    setSchema(res.schema_preview);
    setSql(null);
    setQueryResults(null);
    setCharts([]);
    setReport(null);
    setErrors([]);
    setAgentStates({});
  }, []);

  const handleEvent = useCallback((event: AnalysisEvent) => {
    switch (event.event) {
      case "agent_start":
        if (event.agent) {
          setAgentStates((prev) => ({ ...prev, [event.agent!]: "running" }));
          scrollToBottom();
        }
        break;

      case "agent_end":
        if (event.agent) {
          setAgentStates((prev) => ({
            ...prev,
            [event.agent!]: prev[event.agent!] === "error" ? "error" : "done",
          }));
        }
        break;

      case "sql_preview":
        setSql((event.data as { sql: string }).sql);
        scrollToBottom();
        break;

      case "query_results":
        setQueryResults(event.data as QueryResultData);
        scrollToBottom();
        break;

      case "chart":
        setCharts((prev) => [...prev, event.data as Record<string, unknown>]);
        scrollToBottom();
        break;

      case "report":
        setReport((event.data as { markdown: string }).markdown);
        scrollToBottom();
        break;

      case "agent_error":
        if (event.agent) {
          setAgentStates((prev) => ({ ...prev, [event.agent!]: "error" }));
        }
        setErrors((prev) => [
          ...prev,
          `${event.agent}: ${(event.data as { error: string }).error}`,
        ]);
        break;

      case "error":
        setErrors((prev) => [
          ...prev,
          typeof event.data === "string"
            ? event.data
            : (event.data as { message?: string })?.message || "Unknown error",
        ]);
        break;

      case "done":
        setRunning(false);
        break;
    }
  }, []);

  const handleSend = useCallback(
    async (query: string) => {
      if (!sessionId) return;

      setRunning(true);
      setSql(null);
      setQueryResults(null);
      setCharts([]);
      setReport(null);
      setErrors([]);
      setAgentStates({});

      try {
        if (socketRef.current) {
          socketRef.current.disconnect();
        }

        const socket = new AnalysisSocket(sessionId);
        socketRef.current = socket;

        socket.onEvent(handleEvent);
        await socket.connect();
        socket.send(query);
      } catch {
        setErrors(["无法连接到服务器，请确保后端服务已启动。"]);
        setRunning(false);
      }
    },
    [sessionId, handleEvent]
  );

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="border-b border-border bg-card/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-primary flex items-center justify-center">
            <BarChart3 className="w-5 h-5 text-primary-foreground" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight">DataAnalyst AI</h1>
            <p className="text-xs text-muted-foreground">多 Agent 自动化数据分析</p>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 max-w-6xl mx-auto w-full px-6 py-8 space-y-6">
        {!sessionId ? (
          /* Landing state */
          <div className="flex flex-col items-center justify-center min-h-[60vh] gap-8">
            <div className="text-center space-y-3">
              <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-accent text-primary text-sm font-medium">
                <Sparkles className="w-4 h-4" />
                AI 驱动的数据分析
              </div>
              <h2 className="text-3xl font-bold tracking-tight">
                上传数据，提出问题，获得洞察
              </h2>
              <p className="text-muted-foreground max-w-lg mx-auto">
                五个 AI Agent 协同工作：自动理解数据结构、生成 SQL 查询、
                统计分析、创建可视化图表、撰写分析报告。
              </p>
            </div>
            <div className="w-full max-w-2xl">
              <FileUpload onUploadComplete={handleUpload} />
            </div>
            <div className="grid grid-cols-3 gap-6 w-full max-w-2xl">
              {[
                { icon: FileUp, title: "上传数据", desc: "CSV / Excel / Parquet" },
                { icon: Database, title: "自动分析", desc: "5 个 Agent 协同工作" },
                { icon: BarChart3, title: "可视化报告", desc: "图表 + 文字洞察" },
              ].map((item) => (
                <div
                  key={item.title}
                  className="text-center p-4 rounded-xl bg-card border border-border"
                >
                  <item.icon className="w-8 h-8 text-primary mx-auto mb-2" />
                  <p className="font-medium text-sm">{item.title}</p>
                  <p className="text-xs text-muted-foreground">{item.desc}</p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          /* Analysis workspace */
          <div className="grid grid-cols-1 lg:grid-cols-[1fr_300px] gap-6">
            {/* Left: results panel */}
            <div className="space-y-6 min-w-0">
              {schema && (
                <SchemaPreview schema={schema} fileName={fileName} />
              )}

              {sql && <SQLPreview sql={sql} readonly />}

              {queryResults && <DataTable data={queryResults} />}

              {charts.map((chart, i) => (
                <ChartRenderer key={i} option={chart} />
              ))}

              {report && <ReportView markdown={report} />}

              {errors.length > 0 && (
                <div className="bg-destructive/10 border border-destructive/30 rounded-xl p-4 space-y-1">
                  {errors.map((err, i) => (
                    <p key={i} className="text-sm text-destructive">
                      {err}
                    </p>
                  ))}
                </div>
              )}

              <div ref={resultsEndRef} />

              {/* Chat input */}
              <div className="sticky bottom-4">
                <ChatInput
                  onSend={handleSend}
                  disabled={running}
                  placeholder={
                    running
                      ? "Agent 正在分析中..."
                      : "输入你想分析的问题，如「各产品类别的销售额对比」"
                  }
                />
              </div>
            </div>

            {/* Right sidebar */}
            <div className="space-y-4">
              <AgentProgress agentStates={agentStates} />
              <div className="bg-card rounded-xl border border-border p-4">
                <h3 className="text-sm font-semibold text-card-foreground mb-2">
                  快速提问
                </h3>
                <div className="space-y-2">
                  {[
                    "数据的整体分布情况如何？",
                    "按类别统计各项指标的均值",
                    "找出数据中的异常值",
                    "展示各维度的趋势变化",
                  ].map((q) => (
                    <button
                      key={q}
                      onClick={() => handleSend(q)}
                      disabled={running}
                      className="w-full text-left text-sm px-3 py-2 rounded-lg bg-muted/50 hover:bg-muted text-card-foreground transition-colors disabled:opacity-50"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
