import type { ChatRequest, Conversation, Message, ModelInfo } from "../types";
import { clearToken, getToken } from "./token";

function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function throwIfNotOk(resp: Response): Promise<void> {
  if (resp.ok) return;
  if (resp.status === 401 && getToken()) {
    clearToken();
    location.assign("/login");
  }
  let detail = `请求失败（${resp.status}）`;
  try {
    const body = await resp.json();
    if (body?.detail) {
      detail =
        typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    }
  } catch {
    /* 响应体非 JSON 时用默认文案 */
  }
  throw new Error(detail);
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const resp = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init.headers as Record<string, string> | undefined),
    },
  });
  await throwIfNotOk(resp);
  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

export function login(username: string, password: string) {
  return apiFetch<{ token: string; expires_at: string }>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function getModels() {
  return apiFetch<ModelInfo[]>("/api/models");
}

export function getConversations() {
  return apiFetch<Conversation[]>("/api/conversations");
}

export function renameConversation(id: number, title: string) {
  return apiFetch<Conversation>(`/api/conversations/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
}

export function deleteConversation(id: number) {
  return apiFetch<void>(`/api/conversations/${id}`, { method: "DELETE" });
}

export function getMessages(id: number) {
  return apiFetch<Message[]>(`/api/conversations/${id}/messages`);
}

async function openStream(
  path: string,
  body: unknown,
  signal: AbortSignal,
): Promise<Response> {
  const resp = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(body),
    signal,
  });
  await throwIfNotOk(resp);
  return resp;
}

export function openChatStream(body: ChatRequest, signal: AbortSignal) {
  return openStream("/api/chat", body, signal);
}

export function openRegenerateStream(id: number, model: string, signal: AbortSignal) {
  return openStream(`/api/conversations/${id}/regenerate`, { model }, signal);
}