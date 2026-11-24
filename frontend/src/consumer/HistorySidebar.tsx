import { useRef, useState } from "react";
import { Check, Pencil, Plus, Trash2, X } from "lucide-react";
import { HISTORY_GROUPS, historyGroup, type Conversation } from "./history";

export default function HistorySidebar({
  entries, active, loading, disabled, error, more, onMore, onNew, onOpen, onRename, onDelete,
}: {
  entries: Conversation[];
  active?: string;
  loading: boolean;
  disabled: boolean;
  error: string;
  more: boolean;
  onMore: () => void;
  onNew: () => void;
  onOpen: (id: string) => void;
  onRename: (row: Conversation, title: string) => Promise<boolean>;
  onDelete: (row: Conversation) => Promise<boolean>;
}) {
  const [edit, setEdit] = useState<{ id: string; title: string } | null>(null);
  const [deleting, setDeleting] = useState<Conversation | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);

  return (
    <aside id="consumer-history" className="consumer-history" aria-label="Saved conversations">
      <button className="consumer-new-chat" onClick={onNew} disabled={disabled}>
        <Plus size={16} aria-hidden="true" /> New chat
      </button>
      {error && <p role="alert">{error}</p>}
      {loading && <p role="status">Loading saved chats…</p>}
      {!loading && !entries.length && !error && <p>No saved chats yet.</p>}
      {HISTORY_GROUPS.map((group) => {
        const rows = entries.filter((row) => historyGroup(row.updated_at) === group);
        return rows.length ? (
          <section key={group} aria-label={group}>
            <h2>{group}</h2>
            <ul>
              {rows.map((row) => (
                <li key={row.conversation_id} className={row.conversation_id === active ? "is-active" : ""}>
                  {edit?.id === row.conversation_id ? (
                    <form
                      className="history-rename"
                      onSubmit={async (event) => {
                        event.preventDefault();
                        const title = edit.title.trim();
                        if (!title || disabled) return;
                        if (title === row.title || await onRename(row, title)) setEdit(null);
                      }}
                      onKeyDown={(event) => {
                        if (event.key === "Escape" && !disabled) setEdit(null);
                      }}
                    >
                      <input
                        aria-label="Chat title (up to three words)"
                        value={edit.title}
                        onChange={(event) => setEdit({ ...edit, title: event.target.value })}
                        maxLength={90}
                        autoFocus
                        disabled={disabled}
                      />
                      <button type="button" className="history-edit-action" aria-label="Cancel rename" disabled={disabled} onClick={() => setEdit(null)}>
                        <X size={14} aria-hidden="true" />
                      </button>
                      <button type="submit" className="history-edit-action" aria-label="Save title" disabled={disabled || !edit.title.trim()}>
                        <Check size={14} aria-hidden="true" />
                      </button>
                    </form>
                  ) : <>
                  <button
                    className="history-open"
                    aria-current={row.conversation_id === active ? "true" : undefined}
                    disabled={disabled}
                    onClick={() => onOpen(row.conversation_id)}
                  >
                    {row.title}
                  </button>
                  <button className="history-icon" aria-label={`Rename ${row.title}`} disabled={disabled} onClick={() => setEdit({ id: row.conversation_id, title: row.title })}>
                    <Pencil size={14} aria-hidden="true" />
                  </button>
                  <button className="history-icon" aria-label={`Delete ${row.title}`} disabled={disabled} onClick={() => {
                    setDeleting(row);
                    dialog.current?.showModal();
                  }}>
                    <Trash2 size={14} aria-hidden="true" />
                  </button>
                  </>}
                </li>
              ))}
            </ul>
          </section>
        ) : null;
      })}
      {more && <button className="consumer-new-chat" disabled={disabled || loading} onClick={onMore}>Load more</button>}
      <dialog
        ref={dialog}
        className="history-delete-dialog"
        aria-labelledby="history-delete-heading"
        aria-describedby="history-delete-id"
        onClose={() => setDeleting(null)}
        onCancel={(event) => { if (disabled) event.preventDefault(); }}
      >
        <h2 id="history-delete-heading">Are you sure you want to delete “{deleting?.title}”?</h2>
        <p id="history-delete-id">Conversation ID: <code>{deleting?.conversation_id}</code></p>
        {deleting && error && <p role="alert">{error}</p>}
        <div className="history-delete-actions">
          <button className="consumer-new-chat" disabled={disabled} onClick={() => dialog.current?.close()}>Cancel</button>
          <button
            className="consumer-new-chat history-confirm-delete"
            disabled={disabled}
            onClick={async () => {
              if (deleting && await onDelete(deleting)) dialog.current?.close();
            }}
          >
            Delete chat
          </button>
        </div>
      </dialog>
    </aside>
  );
}
