import { useState } from "react";
import type { KeyboardEvent } from "react";
import { useChatStore } from "../stores/chat";

export default function Composer() {
  const [text, setText] = useState("");
  const streaming = useChatStore((s) => s.streaming);
  const send = useChatStore((s) => s.send);
  const stop = useChatStore((s) => s.stop);

  function submit() {
    const content = text.trim();
    if (!content || streaming) return;
    setText("");
    void send(content);
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <div className="border-t border-gray-200 p-4">
      <div className="mx-auto flex max-w-3xl items-end gap-2">
        <textarea
          rows={2}
          maxLength={32000}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="输入消息，Enter 发送，Shift+Enter 换行"
          className="max-h-40 flex-1 resize-none rounded-xl border border-gray-300 px-3 py-2 outline-none focus:border-blue-500"
        />
        {streaming ? (
          <button
            onClick={stop}
            className="rounded-xl bg-gray-600 px-5 py-2 text-white hover:bg-gray-700"
          >
            停止
          </button>
        ) : (
          <button
            onClick={submit}
            disabled={!text.trim()}
            className="rounded-xl bg-[#4D6BFE] px-5 py-2 text-white hover:bg-blue-600 disabled:opacity-50"
          >
            发送
          </button>
        )}
      </div>
    </div>
  );
}