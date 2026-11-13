# Conversation memory

PostgreSQL holds a UUID per conversation, exact user and final assistant messages ordered by sequence, and derived context linked to the user message that supplied it. Each turn and its context updates commit together. Row locks serialize writes within a conversation.

```text
Conversation UUID
  ├─ Message history → ordered user and assistant turns
  └─ Derived memory  → latest explicit topics, intents and reference bindings
```

Use `--new-conversation` to create an ID, then `--conversation-id UUID` on each generated query. `--reset-conversation UUID` clears derived context while keeping the transcript. `--delete-conversation UUID` deletes both. Migration `0004_conversation` adds these tables.

The store defaults to eight recent messages and 8,000 characters per lookup. Derived context expires for lookup after seven days of inactivity by default. Expiration leaves the transcript stored until deletion.
