"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bot,
  Database,
  Loader2,
  Send,
  Sparkles,
  Square,
  User as UserIcon,
} from "lucide-react";
import { ChartRenderer } from "@/components/chart-renderer";
import { DataTable } from "@/components/data-table";
import { SqlViewer } from "@/components/sql-viewer";
import {
  createConversation,
  getConversation,
  sendMessageStream,
  toChatMessage,
} from "@/services/chat-service";
import type { ChatMessage } from "@/types/api";

const SUGGESTED_QUESTIONS = [
  "How many orders are available?",
  "Which region generated the highest total revenue?",
  "Show total sales by month as a line chart",
  "Find the top 10 customers by total purchase amount",
  "Show the percentage of orders by status as a pie chart",
  "Show products that have never been ordered",
];

function ChatWorkspaceInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const convId = searchParams.get("c");
  const queryClient = useQueryClient();

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const { data: conversation, isLoading: loadingConv } = useQuery({
    queryKey: ["conversation", convId],
    queryFn: () => getConversation(convId!),
    enabled: Boolean(convId),
  });

  useEffect(() => {
    if (conversation?.messages) {
      setMessages(conversation.messages);
    } else if (!convId) {
      setMessages([]);
    }
  }, [conversation, convId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, statusText]);

  const handleSend = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim();
    if (!text || sending) return;

    setError(null);
    if (!overrideText) setInput("");
    setSending(true);
    setStatusText("Connecting to Google ADK & Gemma 4...");

    let targetConvId = convId;
    try {
      if (!targetConvId) {
        const created = await createConversation("New Conversation");
        targetConvId = created.id;
        router.replace(`/chat?c=${targetConvId}`);
      }

      const optimisticUserMsg: ChatMessage = {
        id: `temp-${Date.now()}`,
        conversation_id: targetConvId,
        role: "user",
        content: text,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimisticUserMsg]);

      const controller = new AbortController();
      abortRef.current = controller;

      const res = await sendMessageStream(
        targetConvId,
        text,
        (msg) => setStatusText(msg),
        controller.signal
      );

      setMessages((prev) => [...prev, toChatMessage(res)]);
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
      await queryClient.invalidateQueries({ queryKey: ["conversation", targetConvId] });
    } catch (err) {
      if ((err as Error).name === "AbortError") {
        setStatusText(null);
      } else {
        setError((err as Error).message || "Failed to process your request.");
      }
    } finally {
      abortRef.current = null;
      setSending(false);
      setStatusText(null);
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <header className="h-14 border-b border-border px-6 flex items-center justify-between shrink-0 bg-card/50">
        <div className="flex items-center gap-2 min-w-0">
          <Sparkles className="w-4 h-4 text-indigo-500 shrink-0" />
          <h1 className="text-sm font-semibold truncate">
            {conversation?.title || "DataStudio AI Analyst"}
          </h1>
        </div>
        <span className="text-xs text-muted-foreground hidden sm:inline">
          Read-only PostgreSQL · Local Gemma 4
        </span>
      </header>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6">
        <div className="max-w-4xl mx-auto space-y-6">
          {loadingConv && convId ? (
            <div className="flex items-center justify-center py-20 text-muted-foreground gap-2 text-sm">
              <Loader2 className="w-4 h-4 animate-spin" />
              Loading conversation...
            </div>
          ) : messages.length === 0 ? (
            <div className="py-12 text-center space-y-8">
              <div className="space-y-3">
                <div className="w-12 h-12 rounded-2xl bg-indigo-600/15 border border-indigo-500/30 text-indigo-500 flex items-center justify-center mx-auto">
                  <Database className="w-6 h-6" />
                </div>
                <h2 className="text-2xl font-bold tracking-tight">
                  Ask anything about your PostgreSQL data
                </h2>
                <p className="text-sm text-muted-foreground max-w-lg mx-auto">
                  DataStudio inspects your live database schema, generates validated SQL, and
                  visualizes the results automatically.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 max-w-2xl mx-auto text-left">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleSend(q)}
                    className="rounded-xl border border-border bg-card hover:bg-muted/60 hover:border-indigo-500/40 px-4 py-3 text-xs font-medium text-foreground transition text-left cursor-pointer"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div key={msg.id} className="space-y-3">
                {msg.role === "user" ? (
                  <div className="flex items-start justify-end gap-3">
                    <div className="rounded-2xl rounded-tr-sm bg-indigo-600 text-white px-4 py-2.5 text-sm max-w-[80%] shadow-sm">
                      {msg.content}
                    </div>
                    <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center shrink-0">
                      <UserIcon className="w-4 h-4 text-muted-foreground" />
                    </div>
                  </div>
                ) : (
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-full bg-indigo-600/15 border border-indigo-500/30 text-indigo-500 flex items-center justify-center shrink-0 mt-0.5">
                      <Bot className="w-4 h-4" />
                    </div>
                    <div className="flex-1 min-w-0 space-y-3">
                      <div className="rounded-2xl rounded-tl-sm border border-border bg-card px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap">
                        {msg.content}
                      </div>

                      {msg.generated_sql && (
                        <SqlViewer sql={msg.generated_sql} metadata={msg.query_metadata} />
                      )}

                      {msg.result_data && msg.result_data.rows.length > 0 && (
                        msg.visualization_config && msg.visualization_config.type !== "table" ? (
                          <ChartRenderer
                            data={msg.result_data}
                            config={msg.visualization_config}
                          />
                        ) : (
                          <DataTable
                            data={msg.result_data}
                            title={msg.visualization_config?.title}
                          />
                        )
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))
          )}

          {sending && (
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-full bg-indigo-600/15 border border-indigo-500/30 text-indigo-500 flex items-center justify-center shrink-0">
                <Loader2 className="w-4 h-4 animate-spin" />
              </div>
              <div className="rounded-2xl border border-border bg-card px-4 py-3 text-xs text-muted-foreground">
                {statusText || "Thinking..."}
              </div>
            </div>
          )}

          {error && (
            <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
              {error}
            </div>
          )}

          <div ref={bottomRef} />
        </div>
      </div>

      {/* Input Area */}
      <div className="border-t border-border bg-card/60 px-4 sm:px-6 py-3.5 shrink-0">
        <div className="max-w-4xl mx-auto">
          <div className="flex items-end gap-2 rounded-2xl border border-border bg-background p-2 focus-within:ring-2 focus-within:ring-indigo-500/40">
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your database (Enter to send, Shift+Enter for newline)..."
              className="flex-1 resize-none bg-transparent px-2.5 py-2 text-sm focus:outline-none max-h-36"
            />
            {sending ? (
              <button
                type="button"
                onClick={handleStop}
                title="Stop generation"
                className="flex items-center gap-1.5 rounded-xl bg-red-600 hover:bg-red-500 text-white px-3.5 py-2 text-xs font-medium transition cursor-pointer shrink-0"
              >
                <Square className="w-3.5 h-3.5 fill-current" />
                Stop
              </button>
            ) : (
              <button
                type="button"
                disabled={!input.trim()}
                onClick={() => handleSend()}
                className="flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white px-3.5 py-2 text-xs font-medium transition cursor-pointer shrink-0"
              >
                <Send className="w-3.5 h-3.5" />
                Send
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense
      fallback={
        <div className="flex-1 flex items-center justify-center">
          <Loader2 className="w-6 h-6 animate-spin text-indigo-500" />
        </div>
      }
    >
      <ChatWorkspaceInner />
    </Suspense>
  );
}
