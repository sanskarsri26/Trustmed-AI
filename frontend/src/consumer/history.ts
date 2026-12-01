import type { ChatEvent } from "../lib/api";

export type Conversation = {
  conversation_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};
type Display = Extract<ChatEvent, { type: "done" }>;
type Message = {
  message_id: string;
  role: "user" | "assistant";
  content: string;
  display: Display | null;
};
export type ConversationPage = { conversations: Conversation[]; next_offset: number | null };

const url = "/api/conversations";

async function read<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(response.status === 400
      ? "Enter a title with one to three words."
      : response.status === 404
        ? "This conversation is no longer available."
        : "Could not access saved chats. Try again.");
  }
  return response.json() as Promise<T>;
}

export async function listConversations(offset = 0): Promise<ConversationPage | null> {
  const response = await fetch(`${url}?offset=${offset}`, { cache: "no-store" });
  return response.status === 404 ? null : read<ConversationPage>(response);
}

export async function openConversation(id: string) {
  return read<Conversation & { messages: Message[] }>(
    await fetch(`${url}/${id}`, { cache: "no-store" }),
  );
}

export async function renameConversation(id: string, title: string) {
  return read<Conversation>(await fetch(`${url}/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  }));
}

export async function deleteConversation(id: string) {
  return read<{ deleted: boolean }>(await fetch(`${url}/${id}`, { method: "DELETE" }));
}

export function restoredTurns(messages: Message[]) {
  return messages.flatMap((message, index) => {
    const answer = messages[index + 1];
    if (message.role !== "user" || answer?.role !== "assistant") return [];
    return [{
      id: message.message_id,
      question: message.content,
      answer: answer.content,
      evidence: answer.display?.evidence ?? [],
      trustScore: answer.display?.trust_score_v2 ?? answer.display?.trust_score,
      limited: answer.display?.done_reason === "length",
      status: "ready" as const,
      sample: false,
    }];
  });
}

export const HISTORY_GROUPS = ["Today", "Yesterday", "Previous 7 Days", "Older"] as const;

export function historyGroup(timestamp: string, now = new Date()) {
  const date = new Date(timestamp);
  const dayIndex = (value: Date) =>
    Date.UTC(value.getFullYear(), value.getMonth(), value.getDate()) / 86_400_000;
  const days = dayIndex(now) - dayIndex(date);
  return HISTORY_GROUPS[days <= 0 ? 0 : days === 1 ? 1 : days <= 7 ? 2 : 3];
}
