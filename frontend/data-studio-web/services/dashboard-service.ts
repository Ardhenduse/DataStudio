import { apiFetch } from "@/lib/api-client";

export interface DashboardSummary {
  total_conversations: number;
  total_messages: number;
  total_queries: number;
  avg_execution_time_ms: number;
  database_schemas: number;
  database_tables: number;
  ollama_status: string;
  ollama_model: string;
}

export interface RecentActivity {
  recent_conversations: {
    id: string;
    title: string;
    updated_at: string;
  }[];
  recent_queries: {
    id: string;
    generated_sql: string;
    execution_status: string;
    execution_time_ms: number | null;
    row_count: number | null;
    created_at: string;
  }[];
}

export async function getDashboardSummary(): Promise<DashboardSummary> {
  return apiFetch<DashboardSummary>("/api/dashboard/summary");
}

export async function getRecentActivity(): Promise<RecentActivity> {
  return apiFetch<RecentActivity>("/api/dashboard/recent-activity");
}
