"use client";

import React, { useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, Download, Table2 } from "lucide-react";
import { DataTable } from "@/components/data-table";
import { downloadQueryDataAsCsv } from "@/lib/csv-export";
import type { QueryData, VisualizationConfig } from "@/types/api";

const PALETTE = [
  "#6366f1",
  "#10b981",
  "#f59e0b",
  "#ec4899",
  "#06b6d4",
  "#8b5cf6",
  "#f97316",
  "#14b8a6",
];

interface ChartRendererProps {
  data: QueryData;
  config: VisualizationConfig;
}

export function ChartRenderer({ data, config }: ChartRendererProps) {
  const [viewMode, setViewMode] = useState<"visual" | "table">(
    config.type === "table" ? "table" : "visual"
  );

  const records = useMemo(() => {
    return data.rows.map((row) => {
      const obj: Record<string, string | number | boolean | null> = {};
      data.columns.forEach((col, i) => {
        obj[col] = row[i] ?? null;
      });
      return obj;
    });
  }, [data]);

  if (config.type === "table" || viewMode === "table") {
    return (
      <div className="space-y-2">
        {config.type !== "table" && (
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => setViewMode("visual")}
              className="flex items-center gap-1.5 rounded-md border border-border bg-card px-2.5 py-1 text-xs font-medium hover:bg-muted transition cursor-pointer"
            >
              <BarChart3 className="w-3.5 h-3.5 text-indigo-500" />
              Show Chart
            </button>
          </div>
        )}
        <DataTable data={data} title={config.title} />
      </div>
    );
  }

  if (config.type === "kpi") {
    const valKey = config.value_key || data.columns[0];
    const rawVal = records[0]?.[valKey];
    const displayVal =
      typeof rawVal === "number" ? rawVal.toLocaleString() : String(rawVal ?? "—");
    return (
      <div className="rounded-xl border border-border bg-card p-5 flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-wider text-muted-foreground font-medium">
            {config.label || valKey.replace(/_/g, " ")}
          </p>
          <p className="text-3xl font-bold tracking-tight mt-1 text-foreground">
            {displayVal}
          </p>
          {config.title && (
            <p className="text-xs text-muted-foreground mt-1">{config.title}</p>
          )}
        </div>
        <button
          type="button"
          onClick={() => setViewMode("table")}
          className="flex items-center gap-1 rounded-md border border-border px-2.5 py-1 text-xs text-muted-foreground hover:text-foreground hover:bg-muted transition cursor-pointer"
        >
          <Table2 className="w-3.5 h-3.5" />
          Table
        </button>
      </div>
    );
  }

  const xKey = config.x_axis || data.columns[0];
  const yKey = config.y_axis || data.columns[1] || data.columns[0];
  const series = config.series && config.series.length > 0 ? config.series : [yKey];

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-border bg-muted/30">
        <span className="text-xs font-semibold text-foreground">
          {config.title || "Visualization"}
        </span>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => downloadQueryDataAsCsv(data)}
            className="flex items-center gap-1 rounded-md border border-border bg-background px-2 py-1 text-xs hover:bg-muted transition cursor-pointer"
          >
            <Download className="w-3 h-3" />
            CSV
          </button>
          <button
            type="button"
            onClick={() => setViewMode("table")}
            className="flex items-center gap-1 rounded-md border border-border bg-background px-2 py-1 text-xs hover:bg-muted transition cursor-pointer"
          >
            <Table2 className="w-3 h-3" />
            Table
          </button>
        </div>
      </div>

      <div className="p-4 h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {config.type === "bar" ? (
            <BarChart data={records}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              {series.length > 1 && <Legend />}
              {series.map((s, idx) => (
                <Bar
                  key={s}
                  dataKey={s}
                  fill={PALETTE[idx % PALETTE.length]}
                  radius={[4, 4, 0, 0]}
                />
              ))}
            </BarChart>
          ) : config.type === "horizontal_bar" ? (
            <BarChart data={records} layout="vertical" margin={{ left: 24 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis dataKey={xKey} type="category" width={120} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey={yKey} fill={PALETTE[0]} radius={[0, 4, 4, 0]} />
            </BarChart>
          ) : config.type === "line" ? (
            <LineChart data={records}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              {series.length > 1 && <Legend />}
              {series.map((s, idx) => (
                <Line
                  key={s}
                  type="monotone"
                  dataKey={s}
                  stroke={PALETTE[idx % PALETTE.length]}
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              ))}
            </LineChart>
          ) : config.type === "area" ? (
            <AreaChart data={records}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              {series.map((s, idx) => (
                <Area
                  key={s}
                  type="monotone"
                  dataKey={s}
                  stroke={PALETTE[idx % PALETTE.length]}
                  fill={PALETTE[idx % PALETTE.length]}
                  fillOpacity={0.2}
                />
              ))}
            </AreaChart>
          ) : config.type === "scatter" ? (
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis dataKey={xKey} name={xKey} tick={{ fontSize: 11 }} />
              <YAxis dataKey={yKey} name={yKey} tick={{ fontSize: 11 }} />
              <Tooltip cursor={{ strokeDasharray: "3 3" }} />
              <Scatter data={records} fill={PALETTE[0]} />
            </ScatterChart>
          ) : (
            <PieChart>
              <Tooltip />
              <Legend />
              <Pie
                data={records}
                dataKey={yKey}
                nameKey={xKey}
                cx="50%"
                cy="50%"
                innerRadius={config.type === "donut" ? 55 : 0}
                outerRadius={95}
                paddingAngle={2}
              >
                {records.map((_, idx) => (
                  <Cell key={idx} fill={PALETTE[idx % PALETTE.length]} />
                ))}
              </Pie>
            </PieChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
