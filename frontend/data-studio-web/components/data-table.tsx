"use client";

import React, { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Download, Search } from "lucide-react";
import { downloadQueryDataAsCsv } from "@/lib/csv-export";
import type { QueryData } from "@/types/api";

interface DataTableProps {
  data: QueryData;
  title?: string | null;
  pageSize?: number;
}

export function DataTable({ data, title, pageSize = 10 }: DataTableProps) {
  const [page, setPage] = useState(0);
  const [filter, setFilter] = useState("");

  const filteredRows = useMemo(() => {
    if (!filter.trim()) return data.rows;
    const q = filter.toLowerCase();
    return data.rows.filter((row) =>
      row.some((cell) => cell !== null && String(cell).toLowerCase().includes(q))
    );
  }, [data.rows, filter]);

  const totalPages = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const currentPage = Math.min(page, totalPages - 1);
  const pageRows = filteredRows.slice(
    currentPage * pageSize,
    currentPage * pageSize + pageSize
  );

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 border-b border-border bg-muted/30">
        <div className="text-xs font-semibold text-foreground">
          {title || "Query Results"}{" "}
          <span className="font-normal text-muted-foreground">
            ({filteredRows.length} {filteredRows.length === 1 ? "row" : "rows"})
          </span>
        </div>

        <div className="flex items-center gap-2">
          {data.rows.length > 5 && (
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-muted-foreground absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={filter}
                onChange={(e) => {
                  setFilter(e.target.value);
                  setPage(0);
                }}
                placeholder="Filter rows..."
                className="w-36 sm:w-44 rounded-md border border-border bg-background pl-7 pr-2 py-1 text-xs focus:outline-none focus:ring-1 focus:ring-indigo-500"
              />
            </div>
          )}

          <button
            type="button"
            onClick={() => downloadQueryDataAsCsv(data)}
            className="flex items-center gap-1 rounded-md border border-border bg-background px-2.5 py-1 text-xs font-medium hover:bg-muted transition cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            CSV
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-muted/50 border-b border-border text-muted-foreground">
            <tr>
              {data.columns.map((col) => (
                <th key={col} className="px-3.5 py-2.5 font-semibold whitespace-nowrap">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {pageRows.length === 0 ? (
              <tr>
                <td
                  colSpan={Math.max(1, data.columns.length)}
                  className="px-4 py-6 text-center text-muted-foreground"
                >
                  No matching rows.
                </td>
              </tr>
            ) : (
              pageRows.map((row, rIdx) => (
                <tr key={rIdx} className="hover:bg-muted/30 transition-colors">
                  {row.map((cell, cIdx) => (
                    <td
                      key={cIdx}
                      className="px-3.5 py-2 whitespace-nowrap font-mono text-[11px] sm:text-xs"
                    >
                      {cell === null ? (
                        <span className="text-muted-foreground italic">null</span>
                      ) : typeof cell === "number" ? (
                        cell.toLocaleString()
                      ) : (
                        String(cell)
                      )}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-between px-3.5 py-2 border-t border-border bg-muted/20 text-xs text-muted-foreground">
          <span>
            Page {currentPage + 1} of {totalPages}
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              disabled={currentPage === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="p-1 rounded hover:bg-muted disabled:opacity-40 cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              type="button"
              disabled={currentPage >= totalPages - 1}
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              className="p-1 rounded hover:bg-muted disabled:opacity-40 cursor-pointer"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
