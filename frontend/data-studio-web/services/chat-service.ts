import { apiFetch, getAccessToken, getApiBaseUrl } from "@/lib/api-client";
import type { ChatMessage, Conversation, QueryData, QueryMetadata, ResponseType, VisualizationConfig } from "@/types/api";

export interface SendMessageResponse {
  conversation_id: string;
  message_id: string;
  response_type: ResponseType;
  message: string;
  sql?: string | null;
  data?: QueryData | null;
  visualization?: VisualizationConfig | null;
  metadata?: QueryMetadata | null;
}

export async function listConversations(search?: string): Promise<Conversation[]> {
  const q = search ? `?search=${encodeURIComponent(search)}` : "";
  return apiFetch<Conversation[]>(`/api/chat${q}`);
}

export async function createConversation(title = "New Conversation"): Promise<Conversation> {
  return apiFetch<Conversation>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

export async function getConversation(conversationId: string): Promise<Conversation> {
  return apiFetch<Conversation>(`/api/chat/${conversationId}`);
}

export async function renameConversation(conversationId: string, title: string): Promise<Conversation> {
  return apiFetch<Conversation>(`/api/chat/${conversationId}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
}

export async function deleteConversation(conversationId: string): Promise<void> {
  return apiFetch<void>(`/api/chat/${conversationId}`, {
    method: "DELETE",
  });
}

export async function sendMessageStream(
  conversationId: string,
  content: string,
  onStatus: (message: string) => void,
  signal?: AbortSignal
): Promise<SendMessageResponse> {
  const token = getAccessToken();
  const res = await fetch(
    `${getApiBaseUrl()}/api/chat/${conversationId}/messages/stream`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ content }),
      signal,
    }
  );

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err.detail) detail = err.detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }

  const reader = res.body?.getReader();
  if (!reader) {
    throw new Error("Streaming not supported by browser.");
  }

  const decoder = new TextDecoder();
  let buffer = "";
  let finalResult: SendMessageResponse | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";

    for (const chunk of chunks) {
      const lines = chunk.split("\n");
      let eventType = "message";
      let dataStr = "";
      for (const line of lines) {
        if (line.startsWith("event: ")) {
          eventType = line.slice(7).trim();
        } else if (line.startsWith("data: ")) {
          dataStr += line.slice(6);
        }
      }
      if (!dataStr) continue;
      const parsed = JSON.parse(dataStr);
      if (eventType === "status" && parsed.message) {
        onStatus(parsed.message);
      } else if (eventType === "result") {
        finalResult = parsed as SendMessageResponse;
      } else if (eventType === "error") {
        throw new Error(parsed.detail || "Agent processing failed.");
      }
    }
  }

  if (!finalResult) {
    throw new Error("No response received from AI analyst.");
  }
  return finalResult;
}

export function toChatMessage(res: SendMessageResponse): ChatMessage {
  return {
    id: res.message_id,
    conversation_id: res.conversation_id,
    role: "assistant",
    content: res.message,
    response_type: res.response_type,
    generated_sql: res.sql ?? null,
    result_data: res.data ?? null,
    visualization_config: res.visualization ?? null,
    query_metadata: res.metadata ?? null,
    created_at: new Date().toISOString(),
  };
}
