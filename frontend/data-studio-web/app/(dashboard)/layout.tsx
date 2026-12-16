"use client";

import React, { Suspense } from "react";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
import { Sidebar } from "@/components/sidebar";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth(true);

  return (
    <div className="flex min-h-screen bg-background text-foreground relative">
      {user && (
        <Suspense fallback={<div className="w-68 border-r border-border bg-card" />}>
          <Sidebar user={user} onLogout={logout} />
        </Suspense>
      )}
      <main className="flex-1 min-w-0 flex flex-col">
        {user ? children : <div className="hidden">{children}</div>}
      </main>
      {loading && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-xs">
          <Loader2 className="w-6 h-6 animate-spin text-indigo-500" />
        </div>
      )}
    </div>
  );
}
