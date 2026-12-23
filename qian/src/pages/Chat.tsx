import { useEffect } from "react";
import Composer from "../components/Composer";
import MessageList from "../components/MessageList";
import ModelPicker from "../components/ModelPicker";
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
        <header className="flex items-center gap-2 border-b border-gray-200 px-4 py-2">
          <span className="text-sm text-gray-500">模型</span>
          <ModelPicker />
        </header>
        <MessageList />
        <Composer />
      </main>
    </div>
  );
}