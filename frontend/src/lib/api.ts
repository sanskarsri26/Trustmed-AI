export type Evidence = {
  citation: string;
  chunk_id: string;
  document_id: string;
  title: string | null;
  url: string | null;
  text: string;
  section_title?: string | null;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatEvent =
  | { type: "progress"; stage: "checking_evidence" }
  | { type: "evidence"; evidence: Evidence[]; retrieval_s: number }
  | { type: "token"; content: string }
  | {
      type: "done";
      answer: string;
      evidence: Evidence[];
      usage: { input_tokens: number | null; output_tokens: number | null };
      timing: {
        server_latency_s: number;
        server_ttft_s: number;
        server_generation_s: number;
        retrieval_s: number;
        model_eval_s: number;
      };
      done_reason?: string | null;
      trust_score?: unknown;
      trust_score_v2?: unknown;
      conversation_id?: string;
    }
  | { type: "error"; error: string };

const MAX_STREAM_BYTES = 4 * 1024 * 1024;
const INVALID_STREAM =
  "The API returned an unreadable response. Restart the local API and try again.";
const INCOMPLETE_STREAM =
  "The answer was interrupted. Check the local model and try again.";

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0;
}

function isNullableString(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

function isTokenCount(value: unknown): value is number | null {
  return value === null || (isNumber(value) && Number.isInteger(value));
}

function isEvidence(value: unknown): value is Evidence[] {
  if (!Array.isArray(value)) return false;
  const citations = new Set<string>();
  return value.every((item: unknown) => {
    if (
      !isObject(item) ||
      typeof item.citation !== "string" ||
      !/^[SEP][1-9]\d*$/.test(item.citation) ||
      citations.has(item.citation) ||
      typeof item.chunk_id !== "string" ||
      !item.chunk_id ||
      typeof item.document_id !== "string" ||
      !item.document_id ||
      !isNullableString(item.title) ||
      !isNullableString(item.url) ||
      typeof item.text !== "string" ||
      !item.text ||
      (item.section_title !== undefined &&
        !isNullableString(item.section_title))
    )
      return false;
    citations.add(item.citation);
    return true;
  });
}

function parseEvent(line: string): ChatEvent {
  let value: unknown;
  try {
    value = JSON.parse(line);
  } catch {
    throw new Error(INVALID_STREAM);
  }
  if (!isObject(value)) throw new Error(INVALID_STREAM);
  if (value.type === "progress" && value.stage === "checking_evidence") {
    return { type: "progress", stage: "checking_evidence" };
  }
  if (
    value.type === "evidence" &&
    isEvidence(value.evidence) &&
    isNumber(value.retrieval_s)
  ) {
    return value as ChatEvent;
  }
  if (
    value.type === "token" &&
    typeof value.content === "string" &&
    value.content.length > 0
  ) {
    return value as ChatEvent;
  }
  if (
    value.type === "error" &&
    typeof value.error === "string" &&
    value.error.length > 0
  ) {
    return value as ChatEvent;
  }
  if (
    value.type === "done" &&
    typeof value.answer === "string" &&
    value.answer.length > 0 &&
    isEvidence(value.evidence) &&
    isObject(value.usage) &&
    isTokenCount(value.usage.input_tokens) &&
    isTokenCount(value.usage.output_tokens) &&
    isObject(value.timing) &&
    [
      "server_latency_s",
      "server_ttft_s",
      "server_generation_s",
      "retrieval_s",
      "model_eval_s",
    ].every((key) =>
      isNumber((value.timing as Record<string, unknown>)[key]),
    ) &&
    (value.done_reason === undefined || isNullableString(value.done_reason)) &&
    (value.conversation_id === undefined || typeof value.conversation_id === "string")
  )
    return value as ChatEvent;
  throw new Error(INVALID_STREAM);
}

function throwIfAborted(signal: AbortSignal) {
  if (signal.aborted) throw new DOMException("Request stopped.", "AbortError");
}

function requestBody(messages: ChatMessage[], conversationId?: string, requestId?: string): string {
  if (
    !messages.length ||
    messages.length > 20 ||
    messages.at(-1)?.role !== "user"
  ) {
    throw new Error(
      "Start a new conversation before sending another question.",
    );
  }
  let count = 0;
  for (const message of messages) {
    const length = Array.from(message.content.trim()).length;
    if (
      !["user", "assistant"].includes(message.role) ||
      length < 1 ||
      length > 12000
    ) {
      throw new Error("Keep each message between 1 and 12,000 characters.");
    }
    count += length;
  }
  if (count > 24000)
    throw new Error(
      "This conversation is full. Start a new conversation to continue.",
    );
  const body = JSON.stringify({
    messages,
    conversation_id: conversationId,
    request_id: requestId,
  });
  if (new TextEncoder().encode(body).byteLength > 65536) {
    throw new Error(
      "This conversation is too large. Start a new conversation or shorten your question.",
    );
  }
  return body;
}

function httpError(status: number): Error {
  if (status === 400 || status === 413) {
    return new Error(
      "The API rejected this conversation. Start a new conversation or shorten your question.",
    );
  }
  if (status === 403) {
    return new Error(
      "The API rejected this connection. Run the frontend through its local proxy.",
    );
  }
  if (status === 503) {
    return new Error(
      "The live service is unavailable. Start the TrustMed API, then try again.",
    );
  }
  return new Error(
    `The local API returned HTTP ${status}. Check its terminal and try again.`,
  );
}

export async function streamChat(
  messages: ChatMessage[],
  onEvent: (event: ChatEvent) => void,
  signal: AbortSignal,
  conversationId?: string,
  requestId?: string,
): Promise<void> {
  throwIfAborted(signal);
  const body = requestBody(messages, conversationId, requestId);
  let response: Response;
  try {
    response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-TrustMed-Progress": "1" },
      body,
      signal,
    });
  } catch (error) {
    throwIfAborted(signal);
    if (error instanceof Error && error.name === "AbortError") throw error;
    throw new Error(
      "Cannot reach the local API. Start scripts/serve_local_chat.py and try again.",
    );
  }
  throwIfAborted(signal);
  if (!response.ok) throw httpError(response.status);
  if (!response.body) throw new Error(INCOMPLETE_STREAM);

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  let pending = "";
  let bytes = 0;
  let answer = "";
  let evidenceSeen = false;
  let completed = false;

  const consume = (line: string) => {
    if (!line.trim()) return;
    if (completed) throw new Error(INVALID_STREAM);
    const event = parseEvent(line);
    if (event.type === "error") {
      onEvent(event);
      throw new Error(
        "The live service stopped before finishing. Check the TrustMed API and try again.",
      );
    }
    if (event.type === "evidence") {
      if (evidenceSeen) throw new Error(INVALID_STREAM);
      evidenceSeen = true;
    } else if (!evidenceSeen) {
      throw new Error(INVALID_STREAM);
    } else if (event.type === "token") {
      answer += event.content;
    } else if (event.type === "done") {
      if ((!answer && !isObject(event.trust_score)) || (answer && event.answer !== answer))
        throw new Error(INCOMPLETE_STREAM);
      completed = true;
    }
    onEvent(event);
  };

  try {
    while (true) {
      throwIfAborted(signal);
      let result: ReadableStreamReadResult<Uint8Array>;
      try {
        result = await reader.read();
      } catch {
        throwIfAborted(signal);
        throw new Error(INCOMPLETE_STREAM);
      }
      throwIfAborted(signal);
      if (result.done) break;
      bytes += result.value.byteLength;
      if (bytes > MAX_STREAM_BYTES) throw new Error(INVALID_STREAM);
      try {
        pending += decoder.decode(result.value, { stream: true });
      } catch {
        throw new Error(INVALID_STREAM);
      }
      let newline: number;
      while ((newline = pending.indexOf("\n")) !== -1) {
        const line = pending.slice(0, newline);
        pending = pending.slice(newline + 1);
        consume(line);
        throwIfAborted(signal);
      }
    }
    try {
      pending += decoder.decode();
    } catch {
      throw new Error(INVALID_STREAM);
    }
    consume(pending);
    if (!completed) throw new Error(INCOMPLETE_STREAM);
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}

export async function checkHealth(signal?: AbortSignal): Promise<boolean> {
  if (signal) throwIfAborted(signal);
  try {
    const response = await fetch("/api/health", { signal, cache: "no-store" });
    if (signal) throwIfAborted(signal);
    if (!response.ok) return false;
    const value: unknown = await response.json();
    if (signal) throwIfAborted(signal);
    return isObject(value) && value.ok === true;
  } catch (error) {
    if (signal?.aborted)
      throw new DOMException("Request stopped.", "AbortError");
    if (error instanceof Error && error.name === "AbortError") throw error;
    return false;
  }
}

export function safeSourceUrl(
  value: string | null | undefined,
): string | undefined {
  if (!value) return undefined;
  try {
    const url = new URL(value);
    if (
      !["http:", "https:"].includes(url.protocol) ||
      url.username ||
      url.password
    )
      return undefined;
    return url.href;
  } catch {
    return undefined;
  }
}
