import { afterEach, describe, expect, it, vi } from "vitest";
import { checkHealth, safeSourceUrl, streamChat, type ChatEvent } from "./api";

const evidence = {
  citation: "S1",
  chunk_id: "chunk-a1c",
  document_id: "medlineplus-a1c",
  title: "A1C – 測試",
  url: "https://medlineplus.gov/a1c.html",
  text: "A source passage with exact wording.",
  section_title: null,
};
const answer = "A1C – 測試 [S1].";
const events: ChatEvent[] = [
  { type: "evidence", evidence: [evidence], retrieval_s: 0.2 },
  { type: "token", content: "A1C – " },
  { type: "token", content: "測試 [S1]." },
  {
    type: "done",
    answer,
    evidence: [evidence],
    usage: { input_tokens: 123, output_tokens: 10 },
    timing: {
      server_latency_s: 2.4,
      server_ttft_s: 1.2,
      server_generation_s: 1.1,
      retrieval_s: 0.2,
      model_eval_s: 1.1,
    },
    done_reason: "stop",
  },
];
const messages = [{ role: "user" as const, content: "What does A1C measure?" }];

function wireResponse(value: string, splitEveryByte = false): Response {
  const bytes = new TextEncoder().encode(value);
  return new Response(
    new ReadableStream<Uint8Array>({
      start(controller) {
        if (splitEveryByte) {
          for (let index = 0; index < bytes.length; index += 1) {
            controller.enqueue(bytes.slice(index, index + 1));
          }
        } else {
          controller.enqueue(bytes);
        }
        controller.close();
      },
    }),
    { headers: { "Content-Type": "application/x-ndjson" } },
  );
}

function mockStream(
  lines: unknown[],
  splitEveryByte = false,
  finalNewline = true,
) {
  const payload =
    lines.map((line) => JSON.stringify(line)).join("\r\n") +
    (finalNewline ? "\n" : "");
  const fetch = vi
    .fn()
    .mockResolvedValue(wireResponse(payload, splitEveryByte));
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

afterEach(() => vi.unstubAllGlobals());

describe("streamChat", () => {
  it("reports a grounding milestone before any verified answer text", async () => {
    const progress = { type: "progress", stage: "checking_evidence" };
    mockStream([events[0], progress, ...events.slice(1)], true);
    const observed: ChatEvent[] = [];
    await streamChat(messages, event => observed.push(event), new AbortController().signal);
    expect(observed).toEqual([events[0], progress, ...events.slice(1)]);
  });
  it("preserves separate authoritative and anecdotal source IDs", async () => {
    const sources = [
      { ...evidence, citation: "E1" },
      { ...evidence, citation: "P1", chunk_id: "experience-fixture" },
    ];
    mockStream([...events.slice(0, -1), { ...events.at(-1), evidence: sources }]);
    const receive = vi.fn();
    await streamChat(messages, receive, new AbortController().signal);
    expect(receive).toHaveBeenLastCalledWith(expect.objectContaining({ evidence: sources }));
  });

  it("carries the server conversation ID in the next turn", async () => {
    const id = "a33af6fa-6b78-4f68-9aa8-57d58c04cd61";
    const signal = new AbortController().signal;
    mockStream([...events.slice(0, -1), { ...events.at(-1), conversation_id: id }]);
    let conversationId: string | undefined;
    await streamChat(messages, (event) => {
      if (event.type === "done") conversationId = event.conversation_id;
    }, signal);
    expect(conversationId).toBe(id);
    const fetch = mockStream(events);
    const followup = [{ role: "user" as const, content: "What does it measure?" }];
    await streamChat(followup, vi.fn(), signal, conversationId);
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({
      messages: followup, conversation_id: id,
    });
  });
  it("preserves split UTF-8 characters and parses a final line without a newline", async () => {
    const fetch = mockStream(events, true, false);
    const observed: ChatEvent[] = [];
    const signal = new AbortController().signal;
    await streamChat(messages, (event) => observed.push(event), signal);
    expect(observed).toEqual(events);
    expect(fetch).toHaveBeenCalledWith("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-TrustMed-Progress": "1" },
      body: JSON.stringify({ messages }),
      signal,
    });
  });

  it("reports a backend error after preserving already received evidence", async () => {
    const backendError: ChatEvent = { type: "error", error: "RuntimeError" };
    mockStream([events[0], backendError]);
    const observed: ChatEvent[] = [];
    await expect(
      streamChat(
        messages,
        (event) => observed.push(event),
        new AbortController().signal,
      ),
    ).rejects.toThrow("The live service stopped before finishing");
    expect(observed).toEqual([events[0], backendError]);
  });

  it("rejects malformed JSON and unknown event types", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(wireResponse("{bad json}\n")),
    );
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("unreadable response");
    mockStream([{ type: "unexpected", answer: "Not a valid event" }]);
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("unreadable response");
  });

  it("rejects malformed evidence rather than exposing it as valid citations", async () => {
    mockStream([
      { ...events[0], evidence: [{ ...evidence, citation: "<script>" }] },
    ]);
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("unreadable response");
  });

  it("does not treat a truncated stream as a finished answer", async () => {
    mockStream(events.slice(0, 3));
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("The answer was interrupted");
  });

  it("detects disagreement between streamed content and the final answer", async () => {
    mockStream([
      ...events.slice(0, 3),
      { ...events[3], answer: "Different answer" },
    ]);
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("The answer was interrupted");
  });

  it("rejects non-success HTTP responses without trusting server HTML", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response("<h1>server page</h1>", { status: 503 }),
        ),
    );
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("Start the TrustMed API");
  });

  it("gives a setup action for a network failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Failed to fetch")),
    );
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("Start scripts/serve_local_chat.py");
  });

  it("preserves cancellation before and during streaming", async () => {
    const controller = new AbortController();
    controller.abort();
    const fetch = mockStream(events);
    await expect(
      streamChat(messages, vi.fn(), controller.signal),
    ).rejects.toMatchObject({ name: "AbortError" });
    expect(fetch).not.toHaveBeenCalled();

    const streaming = new AbortController();
    const observed: ChatEvent[] = [];
    mockStream(events);
    await expect(
      streamChat(
        messages,
        (event) => {
          observed.push(event);
          streaming.abort();
        },
        streaming.signal,
      ),
    ).rejects.toMatchObject({ name: "AbortError" });
    expect(observed).toEqual([events[0]]);
  });

  it("rejects input beyond API limits before fetching", async () => {
    const fetch = mockStream(events);
    await expect(
      streamChat(
        Array.from({ length: 21 }, () => messages[0]),
        vi.fn(),
        new AbortController().signal,
      ),
    ).rejects.toThrow("Start a new conversation");
    expect(fetch).not.toHaveBeenCalled();
  });

  it("cancels the source reader when the stream fails", async () => {
    const cancel = vi.fn();
    const payload =
      [events[0], { type: "error", error: "RuntimeError" }]
        .map((event) => JSON.stringify(event))
        .join("\n") + "\n";
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          new ReadableStream<Uint8Array>({
            start(controller) {
              controller.enqueue(new TextEncoder().encode(payload));
            },
            cancel,
          }),
        ),
      ),
    );
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("The live service stopped");
    expect(cancel).toHaveBeenCalledOnce();
  });

  it("bounds response size and releases an oversized stream", async () => {
    const cancel = vi.fn();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          new ReadableStream<Uint8Array>({
            start(controller) {
              controller.enqueue(new Uint8Array(4 * 1024 * 1024 + 1));
            },
            cancel,
          }),
        ),
      ),
    );
    await expect(
      streamChat(messages, vi.fn(), new AbortController().signal),
    ).rejects.toThrow("unreadable response");
    expect(cancel).toHaveBeenCalledOnce();
  });
});

describe("checkHealth", () => {
  it("requires the real API to report ok: true", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response('{"ok":true}')),
    );
    await expect(checkHealth()).resolves.toBe(true);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response('{"ok":false}')),
    );
    await expect(checkHealth()).resolves.toBe(false);
  });

  it("treats unavailable and malformed health responses as offline", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    await expect(checkHealth()).resolves.toBe(false);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("<html>fallback</html>")),
    );
    await expect(checkHealth()).resolves.toBe(false);
  });

  it("preserves an aborted health check", async () => {
    const controller = new AbortController();
    controller.abort();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new DOMException("Aborted", "AbortError")),
    );
    await expect(checkHealth(controller.signal)).rejects.toMatchObject({
      name: "AbortError",
    });
  });
});

describe("safeSourceUrl", () => {
  it("allows explicit HTTP(S) source links", () => {
    expect(safeSourceUrl("https://medlineplus.gov/a1c.html")).toBe(
      "https://medlineplus.gov/a1c.html",
    );
    expect(safeSourceUrl("http://example.org/source")).toBe(
      "http://example.org/source",
    );
  });

  it.each([
    "javascript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "file:///C:/private.txt",
    "//example.org/source",
    "/relative/source",
    "https://trusted.example@evil.example/source",
    "",
    null,
    undefined,
  ])("rejects unsafe or ambiguous URLs: %s", (value) => {
    expect(safeSourceUrl(value)).toBeUndefined();
  });
});
