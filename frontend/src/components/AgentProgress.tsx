"use client";

import { CheckCircle2, Circle, Loader2, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { AGENT_PIPELINE, type AgentStatus } from "@/lib/types";

interface AgentProgressProps {
  agentStates: Record<string, AgentStatus>;
}

const AGENT_LABELS: Record<string, string> = {
  SchemaAgent: "数据理解",
  SQLAgent: "SQL 生成与执行",
  AnalysisAgent: "统计分析",
  VizAgent: "可视化生成",
  ReportAgent: "报告撰写",
};

function StatusIcon({ status }: { status: AgentStatus }) {
  switch (status) {
    case "running":
      return <Loader2 className="w-5 h-5 text-primary animate-spin" />;
    case "done":
      return <CheckCircle2 className="w-5 h-5 text-success" />;
    case "error":
      return <AlertCircle className="w-5 h-5 text-destructive" />;
    default:
      return <Circle className="w-5 h-5 text-border" />;
  }
}

export default function AgentProgress({ agentStates }: AgentProgressProps) {
  return (
    <div className="bg-card rounded-xl border border-border p-5">
      <h3 className="font-semibold text-card-foreground mb-4">Agent 执行进度</h3>
      <div className="space-y-3">
        {AGENT_PIPELINE.map((name, i) => {
          const status = agentStates[name] || "idle";
          return (
            <div key={name} className="flex items-center gap-3">
              <StatusIcon status={status} />
              <div className="flex-1">
                <div
                  className={cn(
                    "text-sm font-medium",
                    status === "idle" && "text-muted-foreground",
                    status === "running" && "text-primary",
                    status === "done" && "text-card-foreground",
                    status === "error" && "text-destructive"
                  )}
                >
                  {AGENT_LABELS[name] || name}
                </div>
              </div>
              {status === "running" && (
                <span className="text-xs text-primary bg-accent px-2 py-0.5 rounded-full">
                  运行中
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
