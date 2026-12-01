import { afterEach, expect, test, vi } from "vitest";
import { streamChat } from "../lib/api";
import { deleteConversation, historyGroup, listConversations, openConversation, renameConversation, restoredTurns } from "./history";

afterEach(() => vi.unstubAllGlobals());

const id = "dcbf9621-32af-44a6-b6fd-6c986386c809";
const requestId = "0a2eca45-4295-4bc0-81a6-e057651f794f";
const evidence = [
  { citation: "E1", chunk_id: "one", document_id: "one", title: "Clinical", url: "https://example.test", text: "Clinical fixture" },
  { citation: "P1", chunk_id: "two", document_id: "two", title: "Druglib", url: null, text: "Patient fixture" },
];
const trust_score = { score_0_10: 8, status: "CALIBRATED" };
const done = {
  type: "done" as const, answer: "Completed [E1] [P1]", evidence, trust_score, conversation_id: id,
  usage: { input_tokens: null, output_tokens: null },
  timing: { server_latency_s: 1, server_ttft_s: 1, server_generation_s: 0, retrieval_s: 0, model_eval_s: 0 },
};

test("v2 streaming and restored history prefer the saved version independently per turn", async () => {
  const v2 = { score_version: "v2", overall_score: 10, patient_share: 1 };
  const current = { ...done, trust_score_v2: v2 };
  const pair = (display: typeof done) => [
    { message_id: "q", role: "user" as const, content: "Question", display: null },
    { message_id: "a", role: "assistant" as const, content: done.answer, display },
  ];
  expect(restoredTurns([...pair(done), ...pair(current)]).map(t => t.trustScore)).toEqual([trust_score, v2]);
  vi.stubGlobal("fetch", vi.fn(async () => new Response([
    { type: "evidence", evidence, retrieval_s: 0 }, { type: "token", content: done.answer }, current,
  ].map(e => JSON.stringify(e)).join("\n") + "\n")));
  const receive = vi.fn();
  await streamChat([{ role: "user", content: "Question" }], receive, new AbortController().signal);
  expect(receive).toHaveBeenLastCalledWith(current);
});

test("reopening restores citations and TrustScore, then continues with the stored UUID", async () => {
  const fetch = vi.fn()
    .mockResolvedValueOnce(Response.json({
      conversation_id: id,
      messages: [
        { message_id: "1", role: "user", content: "What is metformin?", display: null },
        { message_id: "2", role: "assistant", content: done.answer, display: done },
      ],
    }))
    .mockImplementation(async () => new Response([
      { type: "evidence", evidence: [], retrieval_s: 0 },
      { type: "token", content: done.answer },
      done,
    ].map((event) => JSON.stringify(event)).join("\n") + "\n"));
  vi.stubGlobal("fetch", fetch);
  const saved = await openConversation(id);
  expect(restoredTurns(saved.messages)).toEqual([{
    id: "1", question: "What is metformin?", answer: done.answer,
    evidence, trustScore: trust_score, limited: false, status: "ready", sample: false,
  }]);
  for (let attempt = 0; attempt < 2; attempt += 1) {
    await streamChat([{ role: "user", content: "Does it have side effects?" }], vi.fn(),
      new AbortController().signal, saved.conversation_id, requestId);
  }
  expect(fetch.mock.calls[0][0]).toBe(`/api/conversations/${id}`);
  const serialized = fetch.mock.calls.slice(1).map(([, request]) => JSON.parse(request.body));
  expect(serialized).toEqual(Array(2).fill({
    conversation_id: id, request_id: requestId,
    messages: [{ role: "user", content: "Does it have side effects?" }],
  }));
});

test("uses paginated history endpoints and handles rename, delete and missing chats", async () => {
  const fetch = vi.fn()
    .mockResolvedValueOnce(Response.json({ conversations: [], next_offset: 60 }))
    .mockResolvedValueOnce(Response.json({ conversation_id: id, title: "Metformin Follow Ups" }))
    .mockResolvedValueOnce(Response.json({ deleted: true }))
    .mockResolvedValueOnce(new Response(null, { status: 404 }));
  vi.stubGlobal("fetch", fetch);
  expect((await listConversations(30))?.next_offset).toBe(60);
  expect((await renameConversation(id, "Metformin Follow Ups")).title).toBe("Metformin Follow Ups");
  expect(await deleteConversation(id)).toEqual({ deleted: true });
  await expect(openConversation(id)).rejects.toThrow("no longer available");
  expect(fetch.mock.calls[0][0]).toBe("/api/conversations?offset=30");
  expect(fetch.mock.calls[1][1].method).toBe("PATCH");
  expect(fetch.mock.calls[2][1].method).toBe("DELETE");
});

test("groups by local calendar dates", () => {
  const now = new Date(2026, 10, 23, 0, 10);
  expect(historyGroup(new Date(2026, 10, 23, 0, 1).toISOString(), now)).toBe("Today");
  expect(historyGroup(new Date(2026, 10, 22, 23, 59).toISOString(), now)).toBe("Yesterday");
  expect(historyGroup(new Date(2026, 10, 16).toISOString(), now)).toBe("Previous 7 Days");
  expect(historyGroup(new Date(2026, 10, 15).toISOString(), now)).toBe("Older");
});
