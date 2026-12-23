import type { Message } from "../types";
import MarkdownView from "./MarkdownView";
import ReasoningBlock from "./ReasoningBlock";

export default function MessageItem({
  message,
  isLast,
  onRegenerate,
}: {
  message: Message;
  isLast?: boolean;
  onRegenerate?: () => void;
}) {
  if (message.role === "user") {
    return (
      <div className="mb-4 flex justify-end">
        <div className="max-w-[80%] whitespace-pre-wrap rounded-xl bg-[#4D6BFE] px-4 py-2 text-white">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="mb-6">
      {message.reasoning && (
        <ReasoningBlock text={message.reasoning} defaultOpen={false} />
      )}
      <MarkdownView content={message.content} />
      <div className="mt-1 flex items-center gap-2 text-xs text-gray-400">
        {message.model && <span>{message.model}</span>}
        {message.status === "stopped" && (
          <span className="rounded bg-gray-100 px-1.5 py-0.5">已停止</span>
        )}
        {isLast && onRegenerate && message.status !== "error" && (
          <button
            onClick={onRegenerate}
            className="rounded border border-gray-200 px-2 py-0.5 hover:bg-gray-50 hover:text-gray-600"
          >
            重新生成
          </button>
        )}
      </div>
      {message.status === "error" && (
        <div className="mt-1 flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-500">
          <span>生成失败{message.content ? "（已保留部分内容）" : ""}</span>
          {isLast && onRegenerate && (
            <button
              onClick={onRegenerate}
              className="rounded border border-red-200 px-2 py-0.5 hover:bg-red-100"
            >
              重试
            </button>
          )}
        </div>
      )}
    </div>
  );
}