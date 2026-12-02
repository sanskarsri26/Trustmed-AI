import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import {
  ArrowDown,
  ArrowUp,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  ExternalLink,
  FlaskConical,
  Info,
  LoaderCircle,
  PanelLeft,
  Plus,
  Square,
} from "lucide-react";
import {
  checkHealth,
  safeSourceUrl,
  streamChat,
  type Evidence,
} from "../lib/api";
import ConsumerAnswer from "./ConsumerAnswer";
import HistorySidebar from "./HistorySidebar";
import TrustMeter from "./TrustMeter";
import {
  deleteConversation, listConversations, openConversation, renameConversation, restoredTurns,
  type Conversation,
} from "./history";
import { consumerSamples, resolveConsumerSample } from "./samples";

type Mode = "sample" | "live";
type Turn = {
  id: string;
  question: string;
  answer: string;
  evidence: Evidence[];
  status: "ready" | "waiting" | "writing" | "error" | "stopped" | "unavailable";
  sample: boolean;
  limited?: boolean;
  checkingEvidence?: boolean;
  error?: string;
  trustScore?: unknown;
};
type Snapshot = { turns: Turn[]; draft: string; mode: Mode; conversationId?: string };

function Mark({ className = "" }: { className?: string }) {
  return (
    <svg
      className={className}
      width="28"
      height="28"
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
    >
      <path d="M6 7h25v7h-9v19h-7V14H6z" fill="currentColor" />
      <path
        d="m26 25 4 4 7-9"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function domain(url: string | null) {
  return safeSourceUrl(url)
    ? new URL(url!).hostname.replace(/^www\./, "")
    : "URL unavailable";
}

function SourceList({
  turn,
  selectedSource,
  onSelect,
}: {
  turn: Turn;
  selectedSource: string;
  onSelect: (id: string) => void;
}) {
  if (!turn.evidence.length)
    return (
      <p className="consumer-no-sources">
        <BookOpen size={15} aria-hidden="true" />
        No verified source passages{" "}
        {turn.status === "waiting" ? "yet" : "available for this response"}.
      </p>
    );
  return (
    <section
      className="consumer-sources"
      aria-label={`Sources for ${turn.question}`}
    >
      <h3>
        Sources <span>({turn.evidence.length})</span>
      </h3>
      {turn.evidence.map((source) => {
        const id = `source-${turn.id}-${source.citation}`;
        const url = safeSourceUrl(source.url);
        return (
          <details
            id={id}
            tabIndex={-1}
            key={source.citation}
            className={`consumer-source ${selectedSource === id ? "is-selected" : ""}`}
            onToggle={(event) => {
              if (!event.currentTarget.open && selectedSource === id)
                onSelect("");
            }}
          >
            <summary>
              <span className="consumer-source-number">{source.citation}</span>
              <span className="consumer-source-title">
                {source.title || "Untitled source"}
                <small>
                  {source.citation.startsWith("P") && "Patient experience (anecdotal) · "}
                  {domain(source.url)}
                </small>
              </span>
              <ChevronDown size={15} aria-hidden="true" />
            </summary>
            <div className="consumer-source-content">
              {source.section_title && (
                <p className="consumer-source-section">
                  {source.section_title}
                </p>
              )}
              <blockquote>{source.text}</blockquote>
              {url ? (
                <a
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="consumer-original-source"
                >
                  Read original source
                  <ExternalLink size={14} aria-hidden="true" />
                </a>
              ) : (
                <p>No safe source link was supplied.</p>
              )}
              <p className="consumer-passage-id">Passage: {source.chunk_id}</p>
            </div>
          </details>
        );
      })}
      <p className="consumer-source-note">
        Citations make sources inspectable; claim support has not been
        independently verified.
      </p>
    </section>
  );
}

export default function ConsumerApp() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [mode, setMode] = useState<Mode>("live");
  const [conversationId, setConversationId] = useState<string>();
  const [savedChats, setSavedChats] = useState<Conversation[] | null>([]);
  const [historyOpen, setHistoryOpen] = useState(
    () => !window.matchMedia("(max-width: 700px)").matches,
  );
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [nextOffset, setNextOffset] = useState<number | null>(null);
  const historyRequest = useRef(0);
  const [health, setHealth] = useState<"checking" | "online" | "offline">(
    "offline",
  );
  const [healthCheck, setHealthCheck] = useState(0);
  const [selectedSource, setSelectedSource] = useState("");
  const [copied, setCopied] = useState("");
  const [notice, setNotice] = useState("");
  const [undo, setUndo] = useState<Snapshot | null>(null);
  const [showJump, setShowJump] = useState(false);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const requestRef = useRef<AbortController | null>(null);
  const pendingRevealRef = useRef<{ id: string; first: boolean } | null>(null);
  const busy = turns.some(
    (turn) => turn.status === "waiting" || turn.status === "writing",
  );
  const lastTurn = turns.at(-1);
  const followup = consumerSamples.find(
    (sample) => sample.question === lastTurn?.question,
  );

  useLayoutEffect(() => {
    const pending = pendingRevealRef.current;
    if (!pending) return;
    const target = document.getElementById(`turn-${pending.id}`);
    if (!target) return;
    pendingRevealRef.current = null;
    if (pending.first && scrollRef.current) scrollRef.current.scrollTop = 0;
    else revealInConversation(target, "start");
  }, [turns]);

  useEffect(() => {
    if (mode !== "live") return;
    let disposed = false;
    const abort = new AbortController();
    setHealth("checking");
    const timeout = setTimeout(() => {
      if (!disposed) setHealth("offline");
      abort.abort();
    }, 8000);
    checkHealth(abort.signal)
      .then((ok) => {
        if (!disposed) setHealth(ok ? "online" : "offline");
      })
      .catch(() => {
        if (!disposed) setHealth("offline");
      })
      .finally(() => clearTimeout(timeout));
    return () => {
      disposed = true;
      clearTimeout(timeout);
      abort.abort();
    };
  }, [mode, healthCheck]);
  useEffect(() => () => requestRef.current?.abort(), []);
  useEffect(() => {
    void refreshHistory();
    return () => { historyRequest.current += 1; };
  }, []);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => setNotice(""), 4000);
    return () => clearTimeout(id);
  }, [notice]);
  useEffect(() => {
    const scroll = scrollRef.current;
    if (scroll)
      setShowJump(
        turns.length > 0 &&
          scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight > 130,
      );
  }, [turns]);

  function patchTurn(
    id: string,
    patch: Partial<Turn> | ((turn: Turn) => Partial<Turn>),
  ) {
    setTurns((current) =>
      current.map((turn) =>
        turn.id === id
          ? { ...turn, ...(typeof patch === "function" ? patch(turn) : patch) }
          : turn,
      ),
    );
  }

  function revealInConversation(
    target: HTMLElement,
    align: "start" | "nearest",
  ) {
    const scroll = scrollRef.current;
    if (!scroll) return;
    const frame = scroll.getBoundingClientRect();
    const rect = target.getBoundingClientRect();
    const top = rect.top - frame.top + scroll.scrollTop;
    const bottom = top + rect.height;
    if (
      align === "start" ||
      rect.top < frame.top + 20 ||
      rect.height > scroll.clientHeight - 40
    ) {
      scroll.scrollTo({ top: Math.max(0, top - 20), behavior: "auto" });
    } else if (rect.bottom > frame.bottom - 20) {
      scroll.scrollTo({
        top: bottom - scroll.clientHeight + 20,
        behavior: "auto",
      });
    }
  }

  function startOver(nextMode = mode) {
    if (busy || historyBusy) return;
    if (turns.length || draft || nextMode !== mode)
      setUndo({ turns, draft, mode, conversationId });
    setConversationId(undefined);
    setTurns([]);
    setDraft("");
    setMode(nextMode);
    setSelectedSource("");
    setCopied("");
    if (window.matchMedia("(max-width: 700px)").matches) setHistoryOpen(false);
    if (scrollRef.current) scrollRef.current.scrollTop = 0;
    setTimeout(() => inputRef.current?.focus(), 0);
  }

  async function refreshHistory(offset = 0) {
    const sequence = ++historyRequest.current;
    setHistoryLoading(true);
    setHistoryError("");
    try {
      const page = await listConversations(offset);
      if (sequence !== historyRequest.current) return;
      setSavedChats((current) => {
        if (!page) return null;
        if (!offset) return page.conversations;
        const rows = new Map(current?.map((row) => [row.conversation_id, row]));
        for (const row of page.conversations) rows.set(row.conversation_id, row);
        return [...rows.values()];
      });
      setNextOffset(page?.next_offset ?? null);
    } catch (error) {
      if (sequence === historyRequest.current) setHistoryError((error as Error).message);
    } finally {
      if (sequence === historyRequest.current) setHistoryLoading(false);
    }
  }

  async function manageHistory(action: () => Promise<void>) {
    if (busy || historyBusy) return false;
    setHistoryBusy(true);
    setHistoryError("");
    try {
      await action();
      return true;
    } catch (error) {
      setHistoryError((error as Error).message);
      return false;
    } finally {
      setHistoryBusy(false);
    }
  }

  function reopen(id: string) {
    void manageHistory(async () => {
      const saved = await openConversation(id);
      setTurns(restoredTurns(saved.messages));
      setConversationId(saved.conversation_id);
      setMode("live");
      setDraft("");
      setSelectedSource("");
      setCopied("");
      setUndo(null);
      if (window.matchMedia("(max-width: 700px)").matches) setHistoryOpen(false);
      if (scrollRef.current) scrollRef.current.scrollTop = 0;
    });
  }

  function renameSaved(row: Conversation, title: string) {
    return manageHistory(async () => {
      const updated = await renameConversation(row.conversation_id, title);
      setSavedChats((current) => current?.map((item) =>
        item.conversation_id === row.conversation_id ? updated : item,
      ) ?? null);
    });
  }

  function deleteSaved(row: Conversation) {
    return manageHistory(async () => {
      await deleteConversation(row.conversation_id);
      setUndo((current) => current?.conversationId === row.conversation_id ? null : current);
      if (row.conversation_id === conversationId) {
        setConversationId(undefined);
        setTurns([]);
        setDraft("");
        setSelectedSource("");
        setCopied("");
      }
      await refreshHistory();
    });
  }

  async function submit(event?: FormEvent, suppliedQuestion?: string, retryId?: string) {
    event?.preventDefault();
    const question = (suppliedQuestion ?? draft).trim();
    if (!question || busy || historyBusy || requestRef.current) return;
    const id = retryId ?? crypto.randomUUID();
    const next: Turn = {
      id,
      question,
      answer: "",
      evidence: [],
      status: mode === "sample" ? "ready" : "waiting",
      sample: mode === "sample",
    };
    if (mode === "sample") {
      const sample = resolveConsumerSample(question, lastTurn?.question);
      if (sample)
        Object.assign(next, sample, {
          trustScore: sample.evidence.length ? 7.5 : undefined,
        });
      else
        Object.assign(next, {
          status: "unavailable",
          answer:
            "This sample preview has three guided conversations. It cannot generate an answer to this question. Try a question below, or switch to Live Voyager to ask your own.",
        });
    }
    pendingRevealRef.current = { id, first: turns.length === 0 };
    setTurns((current) => retryId
      ? current.map((turn) => turn.id === retryId ? next : turn)
      : [...current, next]);
    setDraft("");
    setUndo(null);
    setSelectedSource("");
    if (mode === "sample") return;
    const abort = new AbortController();
    requestRef.current = abort;
    try {
      await streamChat(
        [{ role: "user", content: question }],
        (event) => {
          if (event.type === "progress") patchTurn(id, { checkingEvidence: true });
          if (event.type === "evidence")
            patchTurn(id, { evidence: event.evidence });
          if (event.type === "token")
            patchTurn(id, (turn) => ({
              answer: turn.answer + event.content,
              status: "writing",
            }));
          if (event.type === "done") {
            setConversationId(event.conversation_id);
            patchTurn(id, {
              answer: event.answer,
              evidence: event.evidence,
              status: "ready",
              limited: event.done_reason === "length",
              trustScore: event.trust_score_v2 ?? event.trust_score,
            });
            void refreshHistory();
          }
        },
        abort.signal,
        conversationId,
        id,
      );
    } catch (error) {
      patchTurn(
        id,
        abort.signal.aborted
          ? { status: "stopped" }
          : {
              status: "error",
              error:
                error instanceof Error
                  ? error.message
                  : "TrustMedAI could not complete the answer. Please try again.",
            },
      );
    } finally {
      if (requestRef.current === abort) requestRef.current = null;
    }
  }

  function inspectSource(turn: Turn, citation: string) {
    const id = `source-${turn.id}-${citation}`;
    setSelectedSource(id);
    const target = document.getElementById(id) as HTMLDetailsElement | null;
    if (target) {
      target.open = true;
      requestAnimationFrame(() => {
        target.focus({ preventScroll: true });
        revealInConversation(target, "nearest");
      });
      window.history.replaceState(
        null,
        "",
        `${window.location.pathname}${window.location.search}#${id}`,
      );
    }
  }

  async function copyAnswer(turn: Turn) {
    if (turn.evidence.some((source) => /^P\d+$/.test(source.citation))) {
      setNotice("Copy is unavailable for answers with patient-experience citations.");
      return;
    }
    try {
      await navigator.clipboard.writeText(turn.answer);
      setCopied(turn.id);
      setNotice("Answer copied.");
    } catch {
      setNotice("Clipboard unavailable. Select the answer text to copy it.");
    }
  }

  function jumpToLatest() {
    const scroll = scrollRef.current;
    if (scroll) {
      scroll.scrollTo({ top: scroll.scrollHeight, behavior: "auto" });
      setShowJump(false);
    }
  }

  return (
    <div className="consumer-shell">
      <a href="#consumer-question" className="consumer-skip">
        Skip to question
      </a>
      <header className="consumer-topbar">
        <a
          href="/"
          className="consumer-brand"
          aria-label="TrustMedAI home"
        >
          <Mark />
          <span>
            TrustMed<span>AI</span>
          </span>
        </a>
        <div className="consumer-topbar-actions">
          {savedChats && (
            <button
              className="consumer-new-chat"
              aria-controls="consumer-history"
              aria-expanded={historyOpen}
              onClick={() => setHistoryOpen(!historyOpen)}
            >
              <PanelLeft size={16} aria-hidden="true" />
              <span>{historyOpen ? "Hide history" : "Show history"}</span>
            </button>
          )}
          <button
            className="consumer-new-chat"
            aria-label="New chat"
            onClick={() => startOver()}
            disabled={busy || historyBusy || (!turns.length && !draft)}
          >
            <Plus size={16} aria-hidden="true" />
            <span>New chat</span>
          </button>
        </div>
      </header>
      <div className={`consumer-workspace ${savedChats && historyOpen ? "has-history" : ""}`}>
      {savedChats && historyOpen && (
        <HistorySidebar
          entries={savedChats}
          active={conversationId}
          loading={historyLoading || historyBusy}
          disabled={busy || historyBusy}
          error={historyError}
          more={nextOffset !== null}
          onMore={() => nextOffset !== null && void refreshHistory(nextOffset)}
          onNew={() => startOver("live")}
          onOpen={reopen}
          onRename={renameSaved}
          onDelete={deleteSaved}
        />
      )}
      <main className="consumer-main">
        <div
          className="consumer-conversation"
          ref={scrollRef}
          onScroll={(event) => {
            const scroll = event.currentTarget;
            setShowJump(
              turns.length > 0 &&
                scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight >
                  130,
            );
          }}
        >
          <section
            className={`consumer-welcome ${turns.length ? "is-compact" : ""}`}
            aria-labelledby="consumer-title"
          >
            <div className="consumer-welcome-copy">
              <h1 id="consumer-title">
                {turns.length ? (
                  "Conversation"
                ) : (
                  <>Medical answers<br />with sources<span>.</span></>
                )}
              </h1>
              {!turns.length && (
                <p>Ask about diabetes, medications, or lab tests.</p>
              )}
            </div>
            {!turns.length && (
              <div className="consumer-starters">
                <h2>What would you like to understand?</h2>
                {consumerSamples.map((sample) => (
                  <button
                    key={sample.id}
                    onClick={() => submit(undefined, sample.question)}
                  >
                    <span>{sample.question}</span>
                    <ChevronRight size={17} aria-hidden="true" />
                  </button>
                ))}
              </div>
            )}
          </section>
          <div className="consumer-turns" aria-label="Conversation">
            {turns.map((turn) => (
              <article
                id={`turn-${turn.id}`}
                className="consumer-turn"
                key={turn.id}
              >
                <div className="consumer-question-row">
                  <p>{turn.question}</p>
                </div>
                <div className="consumer-response">
                  <div className="consumer-response-heading">
                    <Mark />
                    <span>TrustMedAI</span>
                    <small>
                      {turn.sample ? "Sample answer" : "Live response"}
                    </small>
                  </div>
                  {turn.answer && (
                    <ConsumerAnswer
                      text={turn.answer}
                      evidence={turn.evidence}
                      sourcePrefix={`source-${turn.id}`}
                      onSourceSelect={(citation) =>
                        inspectSource(turn, citation)
                      }
                    />
                  )}
                  {(turn.status === "waiting" || turn.status === "writing") && (
                    <div className="consumer-waiting" role="status">
                      <LoaderCircle
                        className="consumer-spinner"
                        size={16}
                        aria-hidden="true"
                      />
                      {turn.status === "writing"
                        ? "Writing from the retrieved passages…"
                        : turn.checkingEvidence
                          ? "Checking the answer against the retrieved evidence…"
                        : turn.evidence.length
                          ? "Sources found. Preparing the answer…"
                          : "Looking for source passages…"}
                    </div>
                  )}
                  {turn.status === "waiting" && (
                    <div className="consumer-loading" aria-hidden="true">
                      <span />
                      <span />
                      <span />
                    </div>
                  )}
                  {turn.status === "error" && (
                    <div className="consumer-error" role="alert">
                      <Info size={17} aria-hidden="true" />
                      <div>
                        <p>{turn.error}</p>
                        <button
                          onClick={() => {
                            setDraft(turn.question);
                            inputRef.current?.focus();
                          }}
                        >
                          Edit and retry
                        </button>
                      </div>
                    </div>
                  )}
                  {turn.status === "stopped" && (
                    <p className="consumer-stopped">
                      Stopped receiving the answer. The request may still finish.
                    </p>
                  )}
                  {lastTurn?.id === turn.id && (turn.status === "error" || turn.status === "stopped") && (
                    <button
                      className="consumer-new-chat"
                      disabled={historyBusy || busy}
                      onClick={() => void submit(undefined, turn.question, turn.id)}
                    >
                      Retry answer
                    </button>
                  )}
                  {turn.limited && (
                    <p className="consumer-stopped">
                      The response limit was reached. This answer may be
                      incomplete.
                    </p>
                  )}
                  <TrustMeter
                    score={turn.trustScore}
                    illustrative={turn.sample}
                    pending={
                      turn.status === "waiting" || turn.status === "writing"
                    }
                  />
                  {turn.status === "unavailable" ? (
                    <div className="consumer-inline-starters">
                      {consumerSamples.map((sample) => (
                        <button
                          key={sample.id}
                          onClick={() => submit(undefined, sample.question)}
                        >
                          {sample.id === "diabetes"
                            ? "Type 2 diabetes"
                            : sample.id === "metformin"
                              ? "Metformin"
                              : "A1C test"}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <SourceList
                      turn={turn}
                      selectedSource={selectedSource}
                      onSelect={setSelectedSource}
                    />
                  )}
                  {turn.status === "ready" && (
                    <div className="consumer-response-actions">
                      <button
                        aria-label="Copy answer"
                        onClick={() => copyAnswer(turn)}
                      >
                        {copied === turn.id ? (
                          <Check size={15} aria-hidden="true" />
                        ) : (
                          <Copy size={15} aria-hidden="true" />
                        )}
                        <span>
                          {copied === turn.id ? "Copied" : "Copy answer"}
                        </span>
                      </button>
                      <span className="consumer-completion" role="status">
                        {turn.limited
                          ? "Response finished; answer may be incomplete"
                          : "Answer complete"}
                      </span>
                    </div>
                  )}
                </div>
              </article>
            ))}
          </div>
          {followup && !busy && lastTurn?.status === "ready" && (
            <div className="consumer-followup">
              <span>Continue the conversation</span>
              <button onClick={() => submit(undefined, followup.followup)}>
                {followup.id === "diabetes"
                  ? "Can this information give me a diagnosis?"
                  : followup.id === "a1c"
                    ? "Compare with a single glucose reading"
                    : "Can this source suggest a personal dose?"}
                <ChevronRight size={15} aria-hidden="true" />
              </button>
            </div>
          )}
        </div>
        <div className="consumer-compose-area">
          {showJump && (
            <button
              className="consumer-jump"
              aria-label="Jump to latest response"
              onClick={jumpToLatest}
            >
              <ArrowDown size={17} aria-hidden="true" />
            </button>
          )}
          <div className="consumer-mode-row">
            <label className="consumer-mode">
              <FlaskConical size={14} aria-hidden="true" />
              <span className="consumer-sr-only">Response mode</span>
              <select
                aria-label="Response mode"
                value={mode}
                disabled={busy}
                onChange={(event) => startOver(event.target.value as Mode)}
              >
                <option value="sample">Sample mode</option>
                <option value="live">Live Voyager</option>
              </select>
              <ChevronDown size={12} aria-hidden="true" />
            </label>
            <span className="consumer-mode-description">
              {mode === "sample"
                ? "Curated examples; no model is running."
                : health === "checking"
                  ? "Connecting to TrustMedAI…"
                  : health === "online"
                    ? "Connected to TrustMedAI."
                    : "TrustMedAI is unavailable."}
            </span>
            {mode === "live" && health === "offline" && (
              <button
                className="consumer-reconnect"
                onClick={() => setHealthCheck((value) => value + 1)}
              >
                Retry connection
              </button>
            )}
          </div>
          <form className="consumer-composer" onSubmit={submit}>
            <label htmlFor="consumer-question" className="consumer-sr-only">
              {turns.length
                ? "Ask a follow-up question"
                : "Your medical question"}
            </label>
            <textarea
              id="consumer-question"
              ref={inputRef}
              rows={2}
              maxLength={12000}
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder={
                turns.length
                  ? "Ask a follow-up question…"
                  : "Type your medical question here…"
              }
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();
                  void submit();
                }
              }}
            />
            <div className="consumer-composer-bottom">
              <span>Please avoid personal or identifying details.</span>
              {busy ? (
                <button
                  className="consumer-send"
                  type="button"
                  aria-label="Stop receiving answer"
                  onClick={() => requestRef.current?.abort()}
                >
                  <Square size={15} fill="currentColor" />
                </button>
              ) : (
                <button
                  className="consumer-send"
                  type="submit"
                  aria-label="Send question"
                  disabled={!draft.trim()}
                >
                  <ArrowUp size={20} />
                </button>
              )}
            </div>
          </form>
          <p className="consumer-footer-note">
            General information only. Check important details with a healthcare
            professional.
          </p>
        </div>
      </main>
      </div>
      {undo && !busy && (
        <div className="consumer-toast" role="status">
          <span>New chat started.</span>
          <button
            onClick={() => {
              setTurns(undo.turns);
              setDraft(undo.draft);
              setMode(undo.mode);
              setConversationId(undo.conversationId);
              setUndo(null);
            }}
          >
            Undo
          </button>
          <button
            aria-label="Dismiss new chat notice"
            onClick={() => setUndo(null)}
          >
            Dismiss
          </button>
        </div>
      )}
      {notice && (
        <div className="consumer-toast" role="status">
          <Info size={15} aria-hidden="true" />
          {notice}
        </div>
      )}
    </div>
  );
}
