import { useEffect, useState } from "react";

export default function ReasoningBlock({
  text,
  defaultOpen,
}: {
  text: string;
  defaultOpen: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);

  useEffect(() => {
    setOpen(defaultOpen);
  }, [defaultOpen]);

  return (
    <div className="mb-2 rounded-lg border border-gray-200 bg-gray-50 text-xs text-gray-500">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-1 px-3 py-2 text-left"
      >
        <span className={`transition-transform ${open ? "rotate-90" : ""}`}>
          ▸
        </span>
        深度思考
      </button>
      {open && (
        <div className="whitespace-pre-wrap border-t border-gray-200 px-3 py-2 leading-5">
          {text}
        </div>
      )}
    </div>
  );
}