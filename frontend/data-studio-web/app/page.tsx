"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, BarChart3, Database, ShieldCheck, Sparkles } from "lucide-react";
import { getAccessToken } from "@/lib/api-client";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    if (getAccessToken()) {
      router.replace("/chat");
    }
  }, [router]);

  return (
    <div className="min-h-screen flex flex-col bg-background text-foreground">
      <header className="border-b border-border px-6 py-4 flex items-center justify-between max-w-6xl w-full mx-auto">
        <div className="flex items-center gap-2.5 font-bold text-lg">
          <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white">
            <Database className="w-5 h-5" />
          </div>
          <span>DataStudio</span>
        </div>
        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="text-sm font-medium text-muted-foreground hover:text-foreground px-3 py-1.5"
          >
            Sign in
          </Link>
          <Link
            href="/signup"
            className="text-sm font-medium rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 transition"
          >
            Get Started
          </Link>
        </div>
      </header>

      <main className="flex-1 flex flex-col items-center justify-center px-6 py-16 text-center max-w-4xl mx-auto">
        <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3.5 py-1 text-xs font-medium text-indigo-400 mb-6">
          <Sparkles className="w-3.5 h-3.5" />
          100% Local AI · Google ADK + Gemma 4 via Ollama
        </div>

        <h1 className="text-4xl sm:text-5xl font-bold tracking-tight leading-tight">
          Talk to your PostgreSQL database in{" "}
          <span className="text-indigo-500">natural language</span>
        </h1>

        <p className="mt-4 text-base sm:text-lg text-muted-foreground max-w-2xl">
          DataStudio inspects your schema, dynamically writes and validates read-only SQL,
          executes queries against PostgreSQL, and renders interactive charts and tables—all
          on your local machine.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link
            href="/signup"
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-6 py-3 text-sm transition shadow-sm"
          >
            Start Analyzing
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/login"
            className="inline-flex items-center gap-2 rounded-xl border border-border bg-card hover:bg-muted font-medium px-6 py-3 text-sm transition"
          >
            Sign in to workspace
          </Link>
        </div>

        <div className="mt-16 grid grid-cols-1 sm:grid-cols-3 gap-5 text-left w-full">
          <div className="rounded-2xl border border-border bg-card p-5 space-y-2">
            <Sparkles className="w-5 h-5 text-indigo-500" />
            <h3 className="font-semibold text-sm">Agentic SQL Generation</h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              Multi-agent Google ADK workflow discovers tables, foreign keys, and JOIN paths dynamically.
            </p>
          </div>
          <div className="rounded-2xl border border-border bg-card p-5 space-y-2">
            <ShieldCheck className="w-5 h-5 text-emerald-500" />
            <h3 className="font-semibold text-sm">Strict Read-Only Security</h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              AST-validated SELECT-only queries executed through an isolated PostgreSQL read-only role.
            </p>
          </div>
          <div className="rounded-2xl border border-border bg-card p-5 space-y-2">
            <BarChart3 className="w-5 h-5 text-amber-500" />
            <h3 className="font-semibold text-sm">Instant Visualizations</h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              Automatically renders KPI cards, bar, line, pie, area, and scatter charts with CSV export.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
