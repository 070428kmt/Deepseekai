import { useEffect } from "react";
import MessageList from "../components/MessageList";
import Sidebar from "../components/Sidebar";
import { useChatStore } from "../stores/chat";

export default function Chat() {
  const init = useChatStore((s) => s.init);

  useEffect(() => {
    void init();
  }, [init]);

  return (
    <div className="flex h-screen">
      <Sidebar />
      <main className="flex min-w-0 flex-1 flex-col">
        <MessageList />
        <div className="border-t border-gray-200 p-4 text-center text-sm text-gray-400">
          输入区（Task 13 实现）
        </div>
      </main>
    </div>
  );
}