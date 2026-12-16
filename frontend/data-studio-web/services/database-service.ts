import { apiFetch } from "@/lib/api-client";
import type { ColumnInfo, QueryData, TableInfo } from "@/types/api";

export async function getSchemas(): Promise<string[]> {
  const res = await apiFetch<{ schemas: string[] }>("/api/database/schemas");
  return res.schemas;
}

export async function getTables(schemaName = "public"): Promise<TableInfo[]> {
  const res = await apiFetch<{ schema_name: string; tables: TableInfo[] }>(
    `/api/database/tables?schema_name=${encodeURIComponent(schemaName)}`
  );
  return res.tables;
}

export async function getTableColumns(
  tableName: string,
  schemaName = "public"
): Promise<ColumnInfo[]> {
  const res = await apiFetch<{ columns: ColumnInfo[] }>(
    `/api/database/tables/${encodeURIComponent(tableName)}/columns?schema_name=${encodeURIComponent(schemaName)}`
  );
  return res.columns;
}

export async function getTableSample(
  tableName: string,
  schemaName = "public",
  limit = 20
): Promise<QueryData & { sql: string; row_count: number; execution_time_ms: number }> {
  return apiFetch(
    `/api/database/tables/${encodeURIComponent(tableName)}/sample?schema_name=${encodeURIComponent(schemaName)}&limit=${limit}`
  );
}

export async function refreshDatabaseSchema(): Promise<{
  message: string;
  schemas: string[];
  table_count: number;
}> {
  return apiFetch("/api/database/refresh-schema", { method: "POST" });
}
