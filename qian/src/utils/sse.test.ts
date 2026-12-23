import { describe, expect, it } from "vitest";
import type { SSEEvent } from "../types";
import { parseFrame, readSSE, splitFrames } from "./sse";

function streamOf(chunks: Uint8Array[]): ReadableStream<Uint8Array> {
  return new ReadableStream({
    start(controller) {
      for (const c of chunks) controller.enqueue(c);
      controller.close();
    },
  });
}

const enc = new TextEncoder();

describe("splitFrames", () => {
  it("帧跨 chunk 截断后拼接", () => {
    const { frames, rest } = splitFrames(
      'event: content\ndata: {"delta":"a"}\n\nevent: co',
    );
    expect(frames).toHaveLength(1);
    expect(rest).toBe("event: co");
  });
});

describe("parseFrame", () => {
  it("解析 event 与 data", () => {
    expect(parseFrame('event: done\ndata: {"finish_reason":"stop"}')).toEqual({
      event: "done",
      data: { finish_reason: "stop" },
    });
  });

  it("非法 JSON 与注释行", () => {
    expect(parseFrame("data: not-json")).toBeNull();
    expect(parseFrame(": ping")).toBeNull();
  });

  it("多行 data 拼接", () => {
    expect(parseFrame('data: {"a":\ndata: 1}')).toEqual({
      event: "message",
      data: { a: 1 },
    });
  });
});

describe("readSSE", () => {
  it("多字节字符跨 chunk 不丢字", async () => {
    const full = 'event: reasoning\ndata: {"delta":"思考"}\n\n';
    const bytes = enc.encode(full);
    const prefixLen = enc.encode('event: reasoning\ndata: {"delta":"').length;
    const cut = prefixLen + 1; // “思”的 3 字节中间切断
    const events: SSEEvent[] = [];
    await readSSE(
      streamOf([bytes.slice(0, cut), bytes.slice(cut)]),
      (ev) => events.push(ev),
    );
    expect(events).toEqual([{ event: "reasoning", data: { delta: "思考" } }]);
  });

  it("半帧缓冲后拼接", async () => {
    const events: SSEEvent[] = [];
    await readSSE(
      streamOf([
        enc.encode('event: content\ndata: {"del'),
        enc.encode('ta":"x"}\n\n'),
      ]),
      (ev) => events.push(ev),
    );
    expect(events).toEqual([{ event: "content", data: { delta: "x" } }]);
  });

  it("流尽处理无尾分隔的余帧", async () => {
    const events: SSEEvent[] = [];
    await readSSE(
      streamOf([enc.encode('event: done\ndata: {"finish_reason":"stop"}')]),
      (ev) => events.push(ev),
    );
    expect(events).toEqual([{ event: "done", data: { finish_reason: "stop" } }]);
  });
});