"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Database,
  KeyRound,
  Link2,
  Loader2,
  RefreshCw,
  Table as TableIcon,
} from "lucide-react";
import { DataTable } from "@/components/data-table";
import {
  getSchemas,
  getTableColumns,
  getTableSample,
  getTables,
  refreshDatabaseSchema,
} from "@/services/database-service";
import { cn } from "@/lib/utils";

export default function ExplorerPage() {
  const queryClient = useQueryClient();
  const [selectedSchema, setSelectedSchema] = useState("public");
  const [selectedTable, setSelectedTable] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const { data: schemas = ["public"] } = useQuery({
    queryKey: ["db-schemas"],
    queryFn: getSchemas,
  });

  const { data: tables = [], isLoading: loadingTables } = useQuery({
    queryKey: ["db-tables", selectedSchema],
    queryFn: () => getTables(selectedSchema),
  });

  const activeTable = selectedTable || tables[0]?.table_name || null;

  const { data: columns = [], isLoading: loadingCols } = useQuery({
    queryKey: ["db-columns", selectedSchema, activeTable],
    queryFn: () => getTableColumns(activeTable!, selectedSchema),
    enabled: Boolean(activeTable),
  });

  const { data: sample, isLoading: loadingSample } = useQuery({
    queryKey: ["db-sample", selectedSchema, activeTable],
    queryFn: () => getTableSample(activeTable!, selectedSchema, 20),
    enabled: Boolean(activeTable),
  });

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await refreshDatabaseSchema();
      await queryClient.invalidateQueries({ queryKey: ["db-schemas"] });
      await queryClient.invalidateQueries({ queryKey: ["db-tables"] });
      await queryClient.invalidateQueries({ queryKey: ["db-columns"] });
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <div className="flex flex-col h-screen">
      <header className="h-14 border-b border-border px-6 flex items-center justify-between shrink-0 bg-card/50">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-indigo-500" />
          <h1 className="text-sm font-semibold">Database Explorer</h1>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedSchema}
            onChange={(e) => {
              setSelectedSchema(e.target.value);
              setSelectedTable(null);
            }}
            className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs focus:outline-none"
          >
            {schemas.map((s) => (
              <option key={s} value={s}>
                Schema: {s}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-1.5 rounded-lg border border-border bg-background hover:bg-muted px-3 py-1.5 text-xs font-medium transition cursor-pointer"
          >
            <RefreshCw className={cn("w-3.5 h-3.5", refreshing && "animate-spin")} />
            Refresh Schema
          </button>
        </div>
      </header>

      <div className="flex-1 flex min-h-0 overflow-hidden">
        {/* Tables List */}
        <div className="w-64 border-r border-border bg-card/30 overflow-y-auto p-3 space-y-1 shrink-0">
          <p className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Tables & Views ({tables.length})
          </p>
          {loadingTables ? (
            <div className="flex items-center gap-2 px-2 py-4 text-xs text-muted-foreground">
              <Loader2 className="w-3.5 h-3.5 animate-spin" /> Loading...
            </div>
          ) : (
            tables.map((t) => (
              <button
                key={t.table_name}
                type="button"
                onClick={() => setSelectedTable(t.table_name)}
                className={cn(
                  "w-full flex items-center justify-between rounded-lg px-2.5 py-2 text-xs transition cursor-pointer text-left",
                  activeTable === t.table_name
                    ? "bg-indigo-600/10 text-indigo-500 font-medium"
                    : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                )}
              >
                <span className="flex items-center gap-2 truncate">
                  <TableIcon className="w-3.5 h-3.5 shrink-0" />
                  <span className="truncate">{t.table_name}</span>
                </span>
                {typeof t.row_estimate === "number" && (
                  <span className="text-[10px] opacity-70">{t.row_estimate}</span>
                )}
              </button>
            ))
          )}
        </div>

        {/* Table Details & Sample Data */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {!activeTable ? (
            <div className="text-center py-20 text-sm text-muted-foreground">
              Select a table to inspect columns and sample records.
            </div>
          ) : (
            <>
              <div>
                <h2 className="text-lg font-bold">
                  {selectedSchema}.{activeTable}
                </h2>
                <p className="text-xs text-muted-foreground">
                  Column definitions, primary keys, foreign key relationships, and sample rows
                </p>
              </div>

              {/* Columns Schema */}
              <div className="rounded-xl border border-border bg-card overflow-hidden">
                <div className="px-4 py-2.5 border-b border-border bg-muted/30 text-xs font-semibold">
                  Columns ({columns.length})
                </div>
                {loadingCols ? (
                  <div className="p-4 text-xs text-muted-foreground">Loading columns...</div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-muted/40 border-b border-border text-muted-foreground">
                        <tr>
                          <th className="px-4 py-2 font-semibold">Column</th>
                          <th className="px-4 py-2 font-semibold">Type</th>
                          <th className="px-4 py-2 font-semibold">Nullable</th>
                          <th className="px-4 py-2 font-semibold">Keys / Relationships</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {columns.map((col) => (
                          <tr key={col.column_name} className="hover:bg-muted/20">
                            <td className="px-4 py-2 font-mono font-medium">
                              {col.column_name}
                            </td>
                            <td className="px-4 py-2 text-muted-foreground font-mono">
                              {col.data_type}
                            </td>
                            <td className="px-4 py-2">
                              {col.is_nullable ? "YES" : "NO"}
                            </td>
                            <td className="px-4 py-2 flex items-center gap-2">
                              {col.is_primary_key && (
                                <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 text-amber-500 px-1.5 py-0.5 text-[10px] font-semibold">
                                  <KeyRound className="w-3 h-3" /> PK
                                </span>
                              )}
                              {col.foreign_key && (
                                <span className="inline-flex items-center gap-1 rounded bg-indigo-500/15 text-indigo-400 px-1.5 py-0.5 text-[10px] font-medium">
                                  <Link2 className="w-3 h-3" />
                                  {col.foreign_key.referenced_table}.
                                  {col.foreign_key.referenced_column}
                                </span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {/* Sample Records */}
              {loadingSample ? (
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Loader2 className="w-4 h-4 animate-spin" /> Loading sample rows...
                </div>
              ) : (
                sample && (
                  <DataTable
                    data={{ columns: sample.columns, rows: sample.rows }}
                    title={`Sample Records (${activeTable})`}
                    pageSize={10}
                  />
                )
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
