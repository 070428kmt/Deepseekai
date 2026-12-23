import { create } from "zustand";
import {
  deleteConversation,
  getConversations,
  getMessages,
  getModels,
  openChatStream,
  openRegenerateStream,
  renameConversation,
} from "../api/client";
import type { Conversation, Message, ModelInfo, SSEEvent } from "../types";
import { readSSE } from "../utils/sse";

interface Draft {
  reasoning: string;
  content: string;
}

interface ChatState {
  models: ModelInfo[];
  model: string;
  conversations: Conversation[];
  currentId: number | null;
  messages: Message[];
  draft: Draft | null;
  streaming: boolean;
  error: string | null;
  init: () => Promise<void>;
  newChat: () => void;
  selectConversation: (id: number) => Promise<void>;
  rename: (id: number, title: string) => Promise<void>;
  remove: (id: number) => Promise<void>;
  setModel: (id: string) => void;
  send: (content: string) => Promise<void>;
  stop: () => void;
  regenerate: () => Promise<void>;
}

let controller: AbortController | null = null;

export const useChatStore = create<ChatState>((set, get) => ({
  models: [],
  model: "",
  conversations: [],
  currentId: null,
  messages: [],
  draft: null,
  streaming: false,
  error: null,

  init: async () => {
    const [models, conversations] = await Promise.all([
      getModels(),
      getConversations(),
    ]);
    set({
      models,
      conversations,
      model: get().model || models[0]?.id || "",
    });
  },

  newChat: () => {
    get().stop();
    set({ currentId: null, messages: [], draft: null, error: null });
  },

  selectConversation: async (id) => {
    get().stop();
    const messages = await getMessages(id);
    set({ currentId: id, messages, draft: null, error: null });
  },

  rename: async (id, title) => {
    const updated = await renameConversation(id, title);
    set({
      conversations: get().conversations.map((c) => (c.id === id ? updated : c)),
    });
  },

  remove: async (id) => {
    if (id === get().currentId) get().stop();
    await deleteConversation(id);
    const conversations = get().conversations.filter((c) => c.id !== id);
    if (id === get().currentId) {
      set({
        conversations,
        currentId: null,
        messages: [],
        draft: null,
        error: null,
      });
    } else {
      set({ conversations });
    }
  },

  setModel: (id) => set({ model: id }),

  send: async (content) => {
    const { streaming, currentId, model, messages } = get();
    if (streaming || !content.trim()) return;
    const tempUser: Message = {
      id: -Date.now(),
      role: "user",
      content,
      reasoning: null,
      model: null,
      status: "done",
      created_at: new Date().toISOString(),
    };
    set({
      messages: [...messages, tempUser],
      draft: { reasoning: "", content: "" },
      streaming: true,
      error: null,
    });
    await consumeStream(
      (signal) => openChatStream({ conversation_id: currentId, model, content }, signal),
      { convId: currentId, titleHint: content, model },
    );
  },

  stop: () => {
    controller?.abort();
  },

  regenerate: async () => {
    const { streaming, currentId, model, messages } = get();
    if (streaming || currentId == null) return;
    const last = messages[messages.length - 1];
    if (!last || last.role !== "assistant") return;
    set({
      messages: messages.slice(0, -1),
      draft: { reasoning: "", content: "" },
      streaming: true,
      error: null,
    });
    await consumeStream(
      (signal) => openRegenerateStream(currentId, model, signal),
      { convId: currentId, model },
    );
  },
}));

async function consumeStream(
  open: (signal: AbortSignal) => Promise<Response>,
  opts: { convId: number | null; titleHint?: string; model: string },
): Promise<void> {
  const set = useChatStore.setState;
  const get = useChatStore.getState;
  controller = new AbortController();
  let convId = opts.convId;
  try {
    const resp = await open(controller.signal);
    await readSSE(resp.body!, (ev: SSEEvent) => {
      if (ev.event === "meta") {
        convId = ev.data.conversation_id;
        const exists = get().conversations.some((c) => c.id === convId);
        if (!exists) {
          const conv: Conversation = {
            id: convId!,
            title: (opts.titleHint ?? "新会话").trim().slice(0, 20),
            model: opts.model,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          };
          set({
            currentId: convId,
            conversations: [conv, ...get().conversations],
          });
        } else {
          set({ currentId: convId });
        }
      } else if (ev.event === "reasoning" || ev.event === "content") {
        const d = get().draft ?? { reasoning: "", content: "" };
        set({
          draft:
            ev.event === "reasoning"
              ? { ...d, reasoning: d.reasoning + ev.data.delta }
              : { ...d, content: d.content + ev.data.delta },
        });
      } else if (ev.event === "error") {
        set({ error: ev.data.message });
      }
    });
  } catch (err) {
    if (!(err instanceof DOMException && err.name === "AbortError")) {
      set({ error: err instanceof Error ? err.message : "发送失败" });
    }
  } finally {
    controller = null;
    if (convId != null) {
      try {
        const [messages, conversations] = await Promise.all([
          getMessages(convId),
          getConversations(),
        ]);
        set({ messages, conversations, currentId: convId });
      } catch {
        /* 刷新失败时保留本地状态 */
      }
    }
    set({ streaming: false, draft: null });
  }
}