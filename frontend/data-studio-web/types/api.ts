export type ResponseType = "text" | "table" | "chart" | "metric" | "mixed";

export type ChartType =
  | "bar"
  | "horizontal_bar"
  | "line"
  | "pie"
  | "donut"
  | "area"
  | "scatter"
  | "kpi"
  | "table";

export interface User {
  id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface HealthResponse {
  status: "healthy" | "degraded";
  app: string;
  environment: string;
  database: {
    status: "connected" | "unavailable";
    version?: string;
    error?: string;
  };
  ollama: {
    status: "connected" | "model_missing" | "unavailable";
    base_url: string;
    configured_model: string;
    model_available: boolean;
    available_models: string[];
  };
  agent_framework: string;
}

export interface QueryData {
  columns: string[];
  rows: (string | number | boolean | null)[][];
}

export interface VisualizationConfig {
  type: ChartType;
  x_axis?: string | null;
  y_axis?: string | null;
  series?: string[] | null;
  title?: string | null;
  value_key?: string | null;
  label?: string | null;
}

export interface QueryMetadata {
  row_count: number;
  execution_time_ms: number;
  truncated?: boolean;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  response_type?: ResponseType | null;
  generated_sql?: string | null;
  result_data?: QueryData | null;
  visualization_config?: VisualizationConfig | null;
  query_metadata?: QueryMetadata | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages?: ChatMessage[];
}

export interface TableInfo {
  schema_name: string;
  table_name: string;
  table_type: string;
  row_estimate?: number | null;
}

export interface ColumnInfo {
  column_name: string;
  data_type: string;
  is_nullable: boolean;
  column_default?: string | null;
  is_primary_key: boolean;
  foreign_key?: {
    referenced_schema: string;
    referenced_table: string;
    referenced_column: string;
  } | null;
}
