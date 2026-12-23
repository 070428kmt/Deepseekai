import { useChatStore } from "../stores/chat";

export default function ModelPicker() {
  const models = useChatStore((s) => s.models);
  const model = useChatStore((s) => s.model);
  const setModel = useChatStore((s) => s.setModel);
  const streaming = useChatStore((s) => s.streaming);

  return (
    <select
      value={model}
      onChange={(e) => setModel(e.target.value)}
      disabled={streaming}
      className="rounded-lg border border-gray-300 bg-white px-2 py-1 text-sm outline-none disabled:opacity-50"
    >
      {models.map((m) => (
        <option key={m.id} value={m.id}>
          {m.name}
        </option>
      ))}
    </select>
  );
}