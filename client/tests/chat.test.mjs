import assert from "node:assert/strict";
import test from "node:test";
import { streamChat, clearChatHistory } from "../lib/api/chat.ts";

function respond(t, body, status = 200) {
  t.mock.method(globalThis, "fetch", async () => new Response(body, { status }));
}

test("server errors reach the chat page", async (t) => {
  respond(t, 'data: {"error":"Model offline"}\n\ndata: [DONE]\n\n');
  await assert.rejects(Array.fromAsync(streamChat("repo", "hello")), /Model offline/);
});

test("a truncated answer is not treated as complete", async (t) => {
  respond(t, 'data: {"token":"partial"}\n\n');
  await assert.rejects(Array.fromAsync(streamChat("repo", "hello")), /ended/i);
});

test("split UTF-8 tokens survive frame boundaries", async (t) => {
  const bytes = new TextEncoder().encode('data: {"token":"π"}\r\n\r\ndata: [DONE]\r\n\r\n');
  respond(t, new ReadableStream({
    start(controller) {
      for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
      controller.close();
    },
  }));
  assert.deepEqual(await Array.fromAsync(streamChat("repo", "hello")), ["π"]);
});

test("a failed deletion rejects so the page can keep history", async (t) => {
  respond(t, "", 500);
  await assert.rejects(clearChatHistory("repo"), /500/);
});
