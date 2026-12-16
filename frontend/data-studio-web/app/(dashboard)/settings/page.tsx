"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Cpu, Database, Moon, Settings, Sun, XCircle } from "lucide-react";
import { useTheme } from "@/components/providers";
import { useAuth } from "@/hooks/use-auth";
import { getSystemHealth } from "@/services/auth-service";

export default function SettingsPage() {
  const { user } = useAuth(true);
  const { theme, setTheme } = useTheme();

  const { data: health, refetch } = useQuery({
    queryKey: ["system-health"],
    queryFn: getSystemHealth,
  });

  return (
    <div className="flex flex-col min-h-screen">
      <header className="h-14 border-b border-border px-6 flex items-center justify-between bg-card/50">
        <div className="flex items-center gap-2">
          <Settings className="w-4 h-4 text-indigo-500" />
          <h1 className="text-sm font-semibold">Settings & System Status</h1>
        </div>
        <button
          type="button"
          onClick={() => refetch()}
          className="rounded-lg border border-border bg-background hover:bg-muted px-3 py-1.5 text-xs font-medium cursor-pointer"
        >
          Re-check Connections
        </button>
      </header>

      <div className="p-6 max-w-3xl w-full mx-auto space-y-6">
        {/* Profile */}
        <section className="rounded-2xl border border-border bg-card p-5 space-y-3">
          <h2 className="text-sm font-semibold">User Profile</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <p className="text-muted-foreground">Name</p>
              <p className="font-medium mt-0.5">{user?.name}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Email</p>
              <p className="font-medium mt-0.5">{user?.email}</p>
            </div>
          </div>
        </section>

        {/* Appearance */}
        <section className="rounded-2xl border border-border bg-card p-5 space-y-3">
          <h2 className="text-sm font-semibold">Appearance</h2>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setTheme("dark")}
              className={`flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-medium cursor-pointer ${
                theme === "dark"
                  ? "border-indigo-500 bg-indigo-500/10 text-indigo-400"
                  : "border-border hover:bg-muted"
              }`}
            >
              <Moon className="w-4 h-4" /> Dark Theme
            </button>
            <button
              type="button"
              onClick={() => setTheme("light")}
              className={`flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-medium cursor-pointer ${
                theme === "light"
                  ? "border-indigo-500 bg-indigo-500/10 text-indigo-500"
                  : "border-border hover:bg-muted"
              }`}
            >
              <Sun className="w-4 h-4" /> Light Theme
            </button>
          </div>
        </section>

        {/* Local Infrastructure Status */}
        <section className="rounded-2xl border border-border bg-card p-5 space-y-4">
          <h2 className="text-sm font-semibold">Local Infrastructure</h2>

          <div className="flex items-center justify-between rounded-xl border border-border p-3.5">
            <div className="flex items-center gap-3">
              <Database className="w-5 h-5 text-indigo-500" />
              <div>
                <p className="text-xs font-semibold">PostgreSQL (DataStudioDB)</p>
                <p className="text-[11px] text-muted-foreground">
                  {health?.database.version || health?.database.error || "Checking..."}
                </p>
              </div>
            </div>
            {health?.database.status === "connected" ? (
              <span className="inline-flex items-center gap-1 text-xs text-emerald-500 font-medium">
                <CheckCircle2 className="w-4 h-4" /> Connected
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs text-red-400 font-medium">
                <XCircle className="w-4 h-4" /> Unavailable
              </span>
            )}
          </div>

          <div className="flex items-center justify-between rounded-xl border border-border p-3.5">
            <div className="flex items-center gap-3">
              <Cpu className="w-5 h-5 text-emerald-500" />
              <div>
                <p className="text-xs font-semibold">
                  Ollama ({health?.ollama.configured_model || "gemma4"})
                </p>
                <p className="text-[11px] text-muted-foreground">
                  {health?.ollama.base_url} · Available:{" "}
                  {health?.ollama.available_models.join(", ") || "None"}
                </p>
              </div>
            </div>
            {health?.ollama.status === "connected" ? (
              <span className="inline-flex items-center gap-1 text-xs text-emerald-500 font-medium">
                <CheckCircle2 className="w-4 h-4" /> Ready
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs text-amber-500 font-medium">
                <XCircle className="w-4 h-4" /> {health?.ollama.status || "Checking"}
              </span>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
