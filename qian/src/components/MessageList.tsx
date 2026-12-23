import { useEffect, useRef } from "react";
import { useChatStore } from "../stores/chat";
import MarkdownView from "./MarkdownView";
import MessageItem from "./MessageItem";
import ReasoningBlock from "./ReasoningBlock";

export default function MessageList() {
  const messages = useChatStore((s) => s.messages);
  const draft = useChatStore((s) => s.draft);
  const streaming = useChatStore((s) => s.streaming);
  const error = useChatStore((s) => s.error);
  const regenerate = useChatStore((s) => s.regenerate);
  const ref = useRef<HTMLDivElement>(null);
  const stick = useRef(true);

  function onScroll() {
    const el = ref.current;
    if (!el) return;
    stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  }

  useEffect(() => {
    const el = ref.current;
    if (el && stick.current) el.scrollTop = el.scrollHeight;
  }, [messages, draft]);

  const last = messages[messages.length - 1];
  const showGlobalError = error && !streaming && last?.status !== "error";

  return (
    <div ref={ref} onScroll={onScroll} className="flex-1 overflow-y-auto px-6 py-4">
      <div className="mx-auto max-w-3xl">
        {messages.length === 0 && !draft && (
          <div className="mt-24 text-center text-gray-400">
            你好，我是你的 AI 助手
          </div>
        )}
        {messages.map((m, i) => (
          <MessageItem
            key={m.id}
            message={m}
            isLast={i === messages.length - 1}
            onRegenerate={
              !streaming &&
              m.role === "assistant" &&
              i === messages.length - 1
                ? regenerate
                : undefined
            }
          />
        ))}
        {draft && (
          <div className="mb-6">
            {draft.reasoning && (
              <ReasoningBlock
                text={draft.reasoning}
                defaultOpen={draft.content.length === 0}
              />
            )}
            {draft.content && <MarkdownView content={draft.content} />}
            <span className="animate-pulse">▍</span>
          </div>
        )}
        {showGlobalError && (
          <div className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-500">
            {error}
          </div>
        )}
      </div>
    </div>
  );
}