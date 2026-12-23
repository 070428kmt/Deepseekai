import { useState } from "react";
import { useChatStore } from "../stores/chat";

export default function Sidebar() {
  const conversations = useChatStore((s) => s.conversations);
  const currentId = useChatStore((s) => s.currentId);
  const newChat = useChatStore((s) => s.newChat);
  const selectConversation = useChatStore((s) => s.selectConversation);
  const rename = useChatStore((s) => s.rename);
  const remove = useChatStore((s) => s.remove);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState("");

  function saveRename(id: number) {
    const title = editTitle.trim();
    if (title) void rename(id, title);
    setEditingId(null);
  }

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-gray-200 bg-gray-50">
      <button
        onClick={newChat}
        className="m-3 rounded-lg border border-gray-300 bg-white py-2 text-sm hover:bg-gray-100"
      >
        ＋ 新会话
      </button>
      <div className="flex-1 overflow-y-auto px-2 pb-3">
        {conversations.map((c) => (
          <div
            key={c.id}
            onClick={() => editingId !== c.id && selectConversation(c.id)}
            className={`group mb-1 flex cursor-pointer items-center rounded-lg px-3 py-2 text-sm ${
              c.id === currentId
                ? "bg-blue-100 text-blue-700"
                : "hover:bg-gray-200"
            }`}
          >
            {editingId === c.id ? (
              <input
                autoFocus
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                onClick={(e) => e.stopPropagation()}
                onKeyDown={(e) => {
                  if (e.key === "Enter") saveRename(c.id);
                }}
                onBlur={() => saveRename(c.id)}
                className="w-full rounded border border-blue-400 bg-white px-1 outline-none"
              />
            ) : (
              <>
                <span className="flex-1 truncate">{c.title}</span>
                <button
                  title="重命名"
                  className="hidden px-1 text-gray-500 hover:text-blue-600 group-hover:block"
                  onClick={(e) => {
                    e.stopPropagation();
                    setEditingId(c.id);
                    setEditTitle(c.title);
                  }}
                >
                  ✏️
                </button>
                <button
                  title="删除"
                  className="hidden px-1 text-gray-500 hover:text-red-600 group-hover:block"
                  onClick={(e) => {
                    e.stopPropagation();
                    if (window.confirm("删除后不可恢复，确定删除该会话？")) {
                      void remove(c.id);
                    }
                  }}
                >
                  🗑️
                </button>
              </>
            )}
          </div>
        ))}
      </div>
    </aside>
  );
}