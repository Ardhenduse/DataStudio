"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Database,
  History,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Settings,
  Sun,
  Trash2,
  Edit3,
  Check,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useTheme } from "@/components/providers";
import { getSystemHealth } from "@/services/auth-service";
import {
  createConversation,
  deleteConversation,
  listConversations,
  renameConversation,
} from "@/services/chat-service";
import type { User } from "@/types/api";

interface SidebarProps {
  user: User;
  onLogout: () => void;
}

export function Sidebar({ user, onLogout }: SidebarProps) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeConvId = searchParams.get("c");
  const queryClient = useQueryClient();
  const { theme, toggleTheme } = useTheme();

  const [collapsed, setCollapsed] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");

  const { data: conversations = [] } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => listConversations(),
  });

  const { data: health } = useQuery({
    queryKey: ["system-health"],
    queryFn: getSystemHealth,
    refetchInterval: 30000,
  });

  const handleNewChat = async () => {
    const conv = await createConversation("New Conversation");
    await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    router.push(`/chat?c=${conv.id}`);
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    await deleteConversation(id);
    await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    if (activeConvId === id) {
      router.push("/chat");
    }
  };

  const startEdit = (e: React.MouseEvent, id: string, currentTitle: string) => {
    e.preventDefault();
    e.stopPropagation();
    setEditingId(id);
    setEditTitle(currentTitle);
  };

  const saveEdit = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (editTitle.trim()) {
      await renameConversation(id, editTitle.trim());
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    }
    setEditingId(null);
  };

  const navItems = [
    { href: "/chat", label: "AI Analyst", icon: MessageSquare },
    { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { href: "/explorer", label: "Database Explorer", icon: Database },
    { href: "/history", label: "Chat History", icon: History },
    { href: "/settings", label: "Settings", icon: Settings },
  ];

  const isHealthy =
    health?.database.status === "connected" && health?.ollama.status === "connected";

  return (
    <aside
      className={cn(
        "flex flex-col border-r border-border bg-card transition-all duration-200 shrink-0 h-screen sticky top-0",
        collapsed ? "w-16" : "w-68"
      )}
    >
      {/* Top Brand */}
      <div className="flex items-center justify-between px-3.5 h-14 border-b border-border">
        {!collapsed && (
          <Link href="/chat" className="flex items-center gap-2.5 font-bold text-sm tracking-tight">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white">
              <Database className="w-4 h-4" />
            </div>
            <span>DataStudio</span>
          </Link>
        )}
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted transition cursor-pointer mx-auto"
        >
          {collapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          type="button"
          onClick={handleNewChat}
          className={cn(
            "w-full flex items-center justify-center gap-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs py-2.5 px-3 transition cursor-pointer shadow-sm",
            collapsed && "px-0"
          )}
        >
          <Plus className="w-4 h-4 shrink-0" />
          {!collapsed && <span>New Chat</span>}
        </button>
      </div>

      {/* Primary Navigation */}
      <nav className="px-2.5 space-y-0.5">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs font-medium transition",
                active
                  ? "bg-indigo-600/10 text-indigo-500"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted/60",
                collapsed && "justify-center px-0"
              )}
              title={collapsed ? item.label : undefined}
            >
              <Icon className="w-4 h-4 shrink-0" />
              {!collapsed && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Recent Conversations */}
      {!collapsed && (
        <div className="mt-4 flex-1 overflow-y-auto px-2.5">
          <p className="px-2.5 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Recent Chats
          </p>
          <div className="space-y-0.5">
            {conversations.slice(0, 15).map((conv) => {
              const isSelected = pathname === "/chat" && activeConvId === conv.id;
              return (
                <div
                  key={conv.id}
                  className={cn(
                    "group flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs transition",
                    isSelected
                      ? "bg-muted text-foreground font-medium"
                      : "text-muted-foreground hover:bg-muted/50 hover:text-foreground"
                  )}
                >
                  {editingId === conv.id ? (
                    <div className="flex items-center gap-1 w-full">
                      <input
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        onClick={(e) => e.stopPropagation()}
                        className="flex-1 bg-background border border-border rounded px-1.5 py-0.5 text-xs focus:outline-none"
                        autoFocus
                      />
                      <button
                        type="button"
                        onClick={(e) => saveEdit(e, conv.id)}
                        className="p-0.5 text-emerald-500 cursor-pointer"
                      >
                        <Check className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.preventDefault();
                          setEditingId(null);
                        }}
                        className="p-0.5 text-muted-foreground cursor-pointer"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ) : (
                    <>
                      <Link
                        href={`/chat?c=${conv.id}`}
                        className="flex-1 truncate pr-2"
                        title={conv.title}
                      >
                        {conv.title}
                      </Link>
                      <div className="hidden group-hover:flex items-center gap-1 shrink-0">
                        <button
                          type="button"
                          onClick={(e) => startEdit(e, conv.id, conv.title)}
                          className="p-0.5 hover:text-foreground cursor-pointer"
                          title="Rename"
                        >
                          <Edit3 className="w-3 h-3" />
                        </button>
                        <button
                          type="button"
                          onClick={(e) => handleDelete(e, conv.id)}
                          className="p-0.5 hover:text-red-500 cursor-pointer"
                          title="Delete"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </>
                  )}
                </div>
              );
            })}
            {conversations.length === 0 && (
              <p className="px-2.5 py-2 text-xs text-muted-foreground/70 italic">
                No conversations yet
              </p>
            )}
          </div>
        </div>
      )}

      {/* Bottom Status & User */}
      <div className="mt-auto border-t border-border p-3 space-y-2.5">
        {!collapsed && (
          <div className="flex items-center justify-between rounded-lg bg-muted/50 px-2.5 py-1.5 text-[11px]">
            <div className="flex items-center gap-2">
              <span
                className={cn(
                  "w-2 h-2 rounded-full",
                  isHealthy ? "bg-emerald-500" : "bg-amber-500"
                )}
              />
              <span className="text-muted-foreground truncate">
                {health?.ollama.status === "connected"
                  ? `Ollama · ${health.ollama.configured_model}`
                  : health?.ollama.status === "model_missing"
                  ? "Pulling gemma4..."
                  : "Ollama offline"}
              </span>
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              title="Toggle theme"
              className="p-1 rounded hover:bg-muted text-muted-foreground hover:text-foreground cursor-pointer"
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </button>
          </div>
        )}

        <div className={cn("flex items-center justify-between gap-2", collapsed && "justify-center")}>
          {!collapsed && (
            <div className="min-w-0">
              <p className="text-xs font-medium truncate">{user.name}</p>
              <p className="text-[11px] text-muted-foreground truncate">{user.email}</p>
            </div>
          )}
          <button
            type="button"
            onClick={onLogout}
            title="Log out"
            className="p-2 rounded-lg text-muted-foreground hover:text-red-500 hover:bg-red-500/10 transition cursor-pointer shrink-0"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}
