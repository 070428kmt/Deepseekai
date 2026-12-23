import { useEffect } from "react";
import Sidebar from "../components/Sidebar";
import { useChatStore } from "../stores/chat";

export default function Chat() {
  const init = useChatStore((s) => s.init);
  const messages = useChatStore((s) => s.messages);
  const draft = useChatStore((s) => s.draft);
  const error = useChatStore((s) => s.error);

  useEffect(() => {
    void init();
  }, [init]);

  return (
    <div className="flex h-screen">
      <Sidebar />
      <main className="flex flex-1 flex-col">
        <div className="flex-1 overflow-y-auto p-6">
          {messages.length === 0 && !draft && (
            <div className="mt-24 text-center text-gray-400">
              你好，我是你的 AI 助手
            </div>
          )}
          {messages.map((m) => (
            <div
              key={m.id}
              className={`mb-4 whitespace-pre-wrap ${m.role === "user" ? "text-right" : ""}`}
            >
              <span
                className={
                  m.role === "user"
                    ? "inline-block rounded-xl bg-[#4D6BFE] px-4 py-2 text-left text-white"
                    : ""
                }
              >
                {m.content}
              </span>
            </div>
          ))}
          {draft && (
            <div className="mb-4 whitespace-pre-wrap text-gray-700">
              {draft.reasoning && (
                <div className="text-xs text-gray-400">{draft.reasoning}</div>
              )}
              {draft.content}▍
            </div>
          )}
          {error && <div className="text-sm text-red-500">{error}</div>}
        </div>
        <div className="border-t border-gray-200 p-4 text-center text-sm text-gray-400">
          输入区（Task 13 实现）
        </div>
      </main>
    </div>
  );
}