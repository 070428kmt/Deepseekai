import type { SSEEvent } from "../types";

export function splitFrames(buffer: string): { frames: string[]; rest: string } {
  const parts = buffer.split("\n\n");
  const rest = parts.pop() ?? "";
  return { frames: parts.filter((p) => p.trim().length > 0), rest };
}

export function parseFrame(frame: string): SSEEvent | null {
  let event = "message";
  const dataLines: string[] = [];
  for (const line of frame.split("\n")) {
    if (line.startsWith(":")) continue;
    if (line.startsWith("event:")) {
      event = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).replace(/^ /, ""));
    }
  }
  if (dataLines.length === 0) return null;
  try {
    return { event, data: JSON.parse(dataLines.join("\n")) };
  } catch {
    return null;
  }
}

export async function readSSE(
  body: ReadableStream<Uint8Array>,
  onEvent: (ev: SSEEvent) => void,
): Promise<void> {
  const decoder = new TextDecoder("utf-8", { fatal: false });
  const reader = body.getReader();
  let buffer = "";
  const emit = (frames: string[]) => {
    for (const f of frames) {
      const ev = parseFrame(f);
      if (ev) onEvent(ev);
    }
  };
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const { frames, rest } = splitFrames(buffer);
      buffer = rest;
      emit(frames);
    }
    buffer += decoder.decode();
    emit(splitFrames(buffer + "\n\n").frames);
  } finally {
    reader.releaseLock();
  }
}