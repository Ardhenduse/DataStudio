"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Clock,
  Cpu,
  Database,
  LayoutDashboard,
  Loader2,
  MessageSquare,
  Terminal,
} from "lucide-react";
import { getDashboardSummary, getRecentActivity } from "@/services/dashboard-service";

export default function DashboardPage() {
  const { data: summary, isLoading: loadingSummary } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: getDashboardSummary,
  });

  const { data: activity, isLoading: loadingActivity } = useQuery({
    queryKey: ["dashboard-activity"],
    queryFn: getRecentActivity,
  });

  const cards = [
    {
      label: "Conversations",
      value: summary?.total_conversations ?? 0,
      icon: MessageSquare,
      color: "text-indigo-500",
    },
    {
      label: "Queries Executed",
      value: summary?.total_queries ?? 0,
      icon: Terminal,
      color: "text-emerald-500",
    },
    {
      label: "Avg Query Time",
      value: `${summary?.avg_execution_time_ms ?? 0} ms`,
      icon: Clock,
      color: "text-amber-500",
    },
    {
      label: "Database Tables",
      value: summary?.database_tables ?? 0,
      icon: Database,
      color: "text-cyan-500",
    },
  ];

  return (
    <div className="flex flex-col min-h-screen">
      <header className="h-14 border-b border-border px-6 flex items-center justify-between bg-card/50">
        <div className="flex items-center gap-2">
          <LayoutDashboard className="w-4 h-4 text-indigo-500" />
          <h1 className="text-sm font-semibold">Analytics Dashboard</h1>
        </div>
        {summary && (
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <Cpu className="w-3.5 h-3.5 text-indigo-500" />
            <span>
              Model: <strong>{summary.ollama_model}</strong> ({summary.ollama_status})
            </span>
          </div>
        )}
      </header>

      <div className="p-6 max-w-6xl w-full mx-auto space-y-6">
        {loadingSummary ? (
          <div className="flex items-center gap-2 text-sm text-muted-foreground py-12 justify-center">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading dashboard metrics...
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {cards.map((c) => {
              const Icon = c.icon;
              return (
                <div
                  key={c.label}
                  className="rounded-2xl border border-border bg-card p-5 flex items-center justify-between"
                >
                  <div>
                    <p className="text-xs text-muted-foreground font-medium">{c.label}</p>
                    <p className="text-2xl font-bold mt-1">{c.value}</p>
                  </div>
                  <div className={`p-3 rounded-xl bg-muted/60 ${c.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                </div>
              );
            })}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recent Conversations */}
          <div className="rounded-2xl border border-border bg-card overflow-hidden">
            <div className="px-4 py-3 border-b border-border flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Recent Conversations
              </h2>
              <Link href="/history" className="text-xs text-indigo-500 hover:underline">
                View all
              </Link>
            </div>
            <div className="divide-y divide-border">
              {loadingActivity ? (
                <div className="p-4 text-xs text-muted-foreground">Loading...</div>
              ) : activity?.recent_conversations.length === 0 ? (
                <div className="p-6 text-center text-xs text-muted-foreground">
                  No conversations yet. Start one in AI Analyst!
                </div>
              ) : (
                activity?.recent_conversations.map((c) => (
                  <Link
                    key={c.id}
                    href={`/chat?c=${c.id}`}
                    className="flex items-center justify-between px-4 py-3 hover:bg-muted/40 transition"
                  >
                    <span className="text-xs font-medium truncate pr-4">{c.title}</span>
                    <span className="text-[11px] text-muted-foreground shrink-0">
                      {new Date(c.updated_at).toLocaleDateString()}
                    </span>
                  </Link>
                ))
              )}
            </div>
          </div>

          {/* Recent Query Logs */}
          <div className="rounded-2xl border border-border bg-card overflow-hidden">
            <div className="px-4 py-3 border-b border-border flex items-center gap-2">
              <Activity className="w-3.5 h-3.5 text-emerald-500" />
              <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Recent SQL Executions
              </h2>
            </div>
            <div className="divide-y divide-border">
              {loadingActivity ? (
                <div className="p-4 text-xs text-muted-foreground">Loading...</div>
              ) : activity?.recent_queries.length === 0 ? (
                <div className="p-6 text-center text-xs text-muted-foreground">
                  No queries executed yet.
                </div>
              ) : (
                activity?.recent_queries.map((q) => (
                  <div key={q.id} className="px-4 py-3 space-y-1">
                    <div className="flex items-center justify-between text-[11px]">
                      <span
                        className={
                          q.execution_status === "success"
                            ? "text-emerald-500 font-medium"
                            : "text-red-400 font-medium"
                        }
                      >
                        {q.execution_status}
                      </span>
                      <span className="text-muted-foreground">
                        {q.row_count ?? 0} rows · {q.execution_time_ms ?? 0} ms
                      </span>
                    </div>
                    <p className="text-xs font-mono text-muted-foreground truncate">
                      {q.generated_sql}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
