"use client";

import React, { useState } from "react";
import { Check, ChevronDown, ChevronRight, Code2, Copy } from "lucide-react";
import type { QueryMetadata } from "@/types/api";

interface SqlViewerProps {
  sql: string;
  metadata?: QueryMetadata | null;
  defaultOpen?: boolean;
}

export function SqlViewer({ sql, metadata, defaultOpen = false }: SqlViewerProps) {
  const [open, setOpen] = useState(defaultOpen);
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(sql);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="rounded-xl border border-border bg-muted/40 overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 text-xs">
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="flex items-center gap-1.5 font-medium text-muted-foreground hover:text-foreground transition cursor-pointer"
        >
          {open ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
          <Code2 className="w-3.5 h-3.5 text-indigo-500" />
          <span>Generated PostgreSQL Query</span>
          {metadata && (
            <span className="ml-2 text-[11px] text-muted-foreground font-normal">
              ({metadata.row_count} {metadata.row_count === 1 ? "row" : "rows"} · {metadata.execution_time_ms} ms)
            </span>
          )}
        </button>

        <button
          type="button"
          onClick={handleCopy}
          className="flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-muted-foreground hover:text-foreground hover:bg-muted transition cursor-pointer"
        >
          {copied ? <Check className="w-3 h-3 text-emerald-500" /> : <Copy className="w-3 h-3" />}
          {copied ? "Copied" : "Copy SQL"}
        </button>
      </div>

      {open && (
        <pre className="border-t border-border bg-card/70 px-3.5 py-3 text-xs font-mono text-foreground overflow-x-auto leading-relaxed">
          <code>{sql}</code>
        </pre>
      )}
    </div>
  );
}
