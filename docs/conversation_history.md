# Local conversation history

The consumer chat at `/consumer.html` uses PostgreSQL for saved conversations. The browser stores no authoritative transcripts locally. Each conversation belongs to a stable server-side admin UUID. A separately stored owner ID lets a future authenticated account have an independent set of conversations.

## Initialize the database once

Stop the local chat backend and confirm your database settings point to the intended **local** PostgreSQL database. Migration `0005_chat_history` checks inbound foreign keys and reports the counts before deleting existing history. It deletes only `conversation_memories`, `conversation_messages`, and `conversations`, in that order, in the migration transaction. Alembic records completion. Starting the application does not run the cleanup.

For an empty database, use `python -m alembic upgrade head`. For the already authorized local legacy history reset, use:

```powershell
python -m alembic -x purge_legacy_conversations=1 upgrade head
```

This permanently removes legacy chats. A normal migration without the flag stops if legacy conversation data is present.

## Enable the private local sidebar

Generate a random `TRUSTMED_LOCAL_ADMIN_TOKEN` of at least 32 ASCII characters. Set the same value in the Python backend and Vite server environments before starting the existing commands. Keep it in an ignored local secret file or private process environment. Do not use a `VITE_` prefix. Run both services on loopback. The Vite server inserts the credential on same-origin loopback requests. The browser never receives it.

The token corresponds to one local admin and is independent of the stable owner UUID, so rotating it preserves history. Every chat and history request in this mode requires the server credential. Every read and mutation is owner-scoped. The existing preview mode uses a separate owner and does not offer history endpoints. Leave the token unset on shared previews and public deployments.

The sidebar creates a conversation when the first answer completes. The optional `POST /api/conversations` endpoint can create an empty conversation explicitly. List requests accept `limit` and `offset`. Detail, rename, and deletion use `/api/conversations/{conversation_id}`. Titles are generated once from the initial question and can be renamed to one to three words.

The browser sends a per-turn request UUID. Retrying the same question with the same UUID returns the saved response if it completed. A failed or incomplete generation does not save a partial transcript. If generation finishes after a disconnect, the completed turn can be recovered from the sidebar or retried with the same UUID. Reopening renders saved text, evidence, and TrustScore without Voyager. The existing bounded context and seven-day memory expiry still apply independently of transcript retention.
