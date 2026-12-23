export interface ModelInfo {
  id: string;
  name: string;
  reasoning: boolean;
}

export interface Conversation {
  id: number;
  title: string;
  model: string;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: number;
  role: "user" | "assistant";
  content: string;
  reasoning: string | null;
  model: string | null;
  status: "done" | "stopped" | "error";
  created_at: string;
}

export interface ChatRequest {
  conversation_id: number | null;
  model: string;
  content: string;
}

export interface SSEEvent {
  event: string;
  data: any;
}