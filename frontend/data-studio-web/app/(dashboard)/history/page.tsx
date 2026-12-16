"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { History, Loader2, MessageSquare, Search, Trash2 } from "lucide-react";
import { deleteConversation, listConversations } from "@/services/chat-service";

export default function HistoryPage() {
  const [search, setSearch] = useState("");
  const queryClient = useQueryClient();

  const { data: conversations = [], isLoading } = useQuery({
    queryKey: ["conversations", search],
    queryFn: () => listConversations(search || undefined),
  });

  const handleDelete = async (id: string) => {
    await deleteConversation(id);
    await queryClient.invalidateQueries({ queryKey: ["conversations"] });
  };

  return (
    <div className="flex flex-col min-h-screen">
      <header className="h-14 border-b border-border px-6 flex items-center justify-between bg-card/50">
        <div className="flex items-center gap-2">
          <History className="w-4 h-4 text-indigo-500" />
          <h1 className="text-sm font-semibold">Conversation History</h1>
        </div>
        <div className="relative w-64">
          <Search className="w-3.5 h-3.5 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search conversations..."
            className="w-full rounded-lg border border-border bg-background pl-8 pr-3 py-1.5 text-xs focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>
      </header>

      <div className="p-6 max-w-4xl w-full mx-auto">
        {isLoading ? (
          <div className="flex items-center justify-center py-16 text-muted-foreground gap-2 text-sm">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading history...
          </div>
        ) : conversations.length === 0 ? (
          <div className="rounded-2xl border border-border bg-card p-12 text-center space-y-2">
            <MessageSquare className="w-8 h-8 text-muted-foreground mx-auto" />
            <p className="text-sm font-medium">No conversations found</p>
            <p className="text-xs text-muted-foreground">
              Start a new chat in AI Analyst to explore your PostgreSQL data.
            </p>
          </div>
        ) : (
          <div className="rounded-2xl border border-border bg-card divide-y divide-border overflow-hidden">
            {conversations.map((conv) => (
              <div
                key={conv.id}
                className="flex items-center justify-between px-4 py-3.5 hover:bg-muted/30 transition"
              >
                <Link href={`/chat?c=${conv.id}`} className="flex-1 min-w-0 pr-4">
                  <p className="text-sm font-medium truncate">{conv.title}</p>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Updated {new Date(conv.updated_at).toLocaleString()}
                  </p>
                </Link>
                <button
                  type="button"
                  onClick={() => handleDelete(conv.id)}
                  title="Delete conversation"
                  className="p-2 rounded-lg text-muted-foreground hover:text-red-500 hover:bg-red-500/10 transition cursor-pointer"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
