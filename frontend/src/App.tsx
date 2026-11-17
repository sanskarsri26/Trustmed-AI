import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  ArrowDownToLine,
  ArrowUp,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  FlaskConical,
  GitBranch,
  Info,
  LoaderCircle,
  Menu,
  MessageSquare,
  Plus,
  RotateCcw,
  Search,
  ShieldCheck,
  Square,
  X,
} from "lucide-react";
import Answer from "./components/Answer";
import EvidenceReader, {
  SourcePassage,
  sourceDomain,
} from "./components/EvidenceReader";
import PipelinePreview from "./components/PipelinePreview";
import "./components/pipeline.css";
import {
  samples,
  findSample,
  sampleFollowup,
  sampleSourceNote,
  type Sample,
} from "./data/samples";
import {
  checkHealth,
  streamChat,
  type ChatEvent,
  type ChatMessage,
  type Evidence,
} from "./lib/api";

type Mode = "sample" | "live";
type View = "ask" | "sources" | "pipeline" | "about";
type Turn = {
  id: string;
  question: string;
  answer: string;
  evidence: Evidence[];
  status: "ready" | "loading" | "streaming" | "error" | "stopped";
  sample: boolean;
  error?: string;
  retrieval?: number;
  timing?: Extract<ChatEvent, { type: "done" }>["timing"];
  usage?: Extract<ChatEvent, { type: "done" }>["usage"];
  limited?: boolean;
};
type Conversation = { id: string; title: string; mode: Mode; turns: Turn[] };
const uid = () => crypto.randomUUID();
const initialSample = samples[0];
const firstConversation: Conversation = {
  id: "walkthrough",
  title: initialSample.title,
  mode: "sample",
  turns: [
    {
      id: "walkthrough-turn",
      question: initialSample.question,
      answer: initialSample.answer,
      evidence: initialSample.evidence,
      status: "ready",
      sample: true,
    },
  ],
};

function useLocationState() {
  const [params, setParams] = useState(
    () => new URLSearchParams(window.location.search),
  );
  useEffect(() => {
    const update = () => setParams(new URLSearchParams(window.location.search));
    window.addEventListener("popstate", update);
    return () => window.removeEventListener("popstate", update);
  }, []);
  const change = (values: Record<string, string | undefined>) => {
    const next = new URLSearchParams(window.location.search);
    Object.entries(values).forEach(([key, value]) =>
      value ? next.set(key, value) : next.delete(key),
    );
    window.history.pushState(
      null,
      "",
      `${window.location.pathname}${next.size ? `?${next}` : ""}`,
    );
    setParams(next);
  };
  return [params, change] as const;
}

function Brand() {
  return (
    <span className="brand">
      <svg
        width="31"
        height="31"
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
      <span>
        TrustMed<span className="brand-ai">AI</span>
      </span>
    </span>
  );
}

function ResearchDetails({ turn }: { turn?: Turn }) {
  return (
    <div className="research-details">
      <h2>Research details</h2>
      <p className="muted">What is available for this answer.</p>
      <dl className="research-facts">
        <div>
          <dt>Response origin</dt>
          <dd>
            {turn?.sample
              ? "Curated walkthrough"
              : turn
                ? "Local backend"
                : "No response yet"}
          </dd>
        </div>
        <div>
          <dt>Retrieval</dt>
          <dd>
            {turn?.sample
              ? "Sample passages"
              : turn
                ? "Backend configuration"
                : "Not run"}
          </dd>
        </div>
        <div>
          <dt>Specialist execution</dt>
          <dd>Not connected to chat</dd>
        </div>
        <div>
          <dt>Claim verification</dt>
          <dd>Not implemented</dd>
        </div>
        <div>
          <dt>TrustScore</dt>
          <dd>Not computed</dd>
        </div>
        <div>
          <dt>Retrieval time</dt>
          <dd>
            {turn?.retrieval !== undefined
              ? `${turn.retrieval.toFixed(2)} s`
              : "Not measured"}
          </dd>
        </div>
        <div>
          <dt>Response time</dt>
          <dd>
            {turn?.timing
              ? `${turn.timing.server_latency_s.toFixed(2)} s`
              : "Not measured"}
          </dd>
        </div>
        <div>
          <dt>Output tokens</dt>
          <dd>{turn?.usage?.output_tokens ?? "Not supplied"}</dd>
        </div>
      </dl>
      <div className="quiet-note">
        <Info size={16} aria-hidden="true" />
        <p>
          Source links make an answer inspectable. They do not establish medical
          correctness.
        </p>
      </div>
    </div>
  );
}

export default function App() {
  const [params, changeParams] = useLocationState();
  const view: View = ["ask", "sources", "pipeline", "about"].includes(
    params.get("view") || "",
  )
    ? (params.get("view") as View)
    : "ask";
  const panel = ["sources", "research", "experiences"].includes(
    params.get("panel") || "",
  )
    ? params.get("panel")!
    : "sources";
  const [conversations, setConversations] = useState<Conversation[]>([
    firstConversation,
  ]);
  const [activeId, setActiveId] = useState(firstConversation.id);
  const [focusedTurnId, setFocusedTurnId] = useState("walkthrough-turn");
  const [selectedCitation, setSelectedCitation] = useState("S1");
  const [draft, setDraft] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [health, setHealth] = useState<"checking" | "online" | "offline">(
    "offline",
  );
  const [toast, setToast] = useState("");
  const [copiedId, setCopiedId] = useState("");
  const [librarySource, setLibrarySource] = useState("");
  const controller = useRef<AbortController | null>(null);
  const draftRef = useRef<HTMLTextAreaElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);
  const menuTriggerRef = useRef<HTMLButtonElement>(null);
  const latestQuestionRef = useRef<HTMLDivElement>(null);
  const active =
    conversations.find((item) => item.id === activeId) || conversations[0];
  const mode = active.mode;
  const latestTurn = active.turns.at(-1);
  const turn =
    active.turns.find((item) => item.id === focusedTurnId) || latestTurn;
  const busy = conversations.some((item) =>
    item.turns.some((entry) => ["loading", "streaming"].includes(entry.status)),
  );
  const selectedSample = samples.find(
    (item) => item.question === latestTurn?.question,
  );
  const sources = turn?.evidence || [];
  const mobileEvidence = params.get("mobile") === "evidence";

  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(""), 3500);
    return () => clearTimeout(id);
  }, [toast]);
  useEffect(() => {
    if (mode !== "live") return;
    const abort = new AbortController();
    setHealth("checking");
    checkHealth(abort.signal)
      .then((ok) => setHealth(ok ? "online" : "offline"))
      .catch(() => {
        if (!abort.signal.aborted) setHealth("offline");
      });
    return () => abort.abort();
  }, [mode, activeId]);
  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    if (!menuOpen) return;
    const controls = () => [
      ...(sidebarRef.current?.querySelectorAll<HTMLButtonElement>(
        "button:not(:disabled)",
      ) || []),
    ];
    controls()[0]?.focus();
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        menuTriggerRef.current?.focus();
      }
      if (event.key === "Tab") {
        const items = controls(),
          first = items[0],
          last = items.at(-1);
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last?.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first?.focus();
        }
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [menuOpen]);
  useEffect(() => {
    document.title = `TrustMedAI — ${view === "ask" ? "Evidence workspace" : view === "sources" ? "Source library" : view === "pipeline" ? "Pipeline preview" : "About the project"}`;
  }, [view]);

  const navigate = (next: View) => {
    changeParams({
      view: next === "ask" ? undefined : next,
      mobile: undefined,
    });
    setMenuOpen(false);
  };
  const newConversation = (nextMode: Mode = mode) => {
    if (busy) return;
    const conversation: Conversation = {
      id: uid(),
      title: "New conversation",
      mode: nextMode,
      turns: [],
    };
    setConversations((current) => [conversation, ...current]);
    setActiveId(conversation.id);
    setFocusedTurnId("");
    setDraft("");
    setMenuOpen(false);
    changeParams({ view: undefined, mobile: undefined });
    setTimeout(() => draftRef.current?.focus(), 0);
  };
  const openSample = (sample: Sample) => {
    if (busy) return;
    const id = uid(),
      turnId = uid();
    const conversation: Conversation = {
      id,
      title: sample.title,
      mode: "sample",
      turns: [
        {
          id: turnId,
          question: sample.question,
          answer: sample.answer,
          evidence: sample.evidence,
          status: "ready",
          sample: true,
        },
      ],
    };
    setConversations((current) => [conversation, ...current]);
    setActiveId(id);
    setFocusedTurnId(turnId);
    setSelectedCitation("S1");
    setMenuOpen(false);
    setDraft("");
    changeParams({ view: undefined, mobile: undefined, panel: "sources" });
  };
  const patchTurn = (
    conversationId: string,
    turnId: string,
    patch: Partial<Turn> | ((current: Turn) => Partial<Turn>),
  ) =>
    setConversations((current) =>
      current.map((item) =>
        item.id !== conversationId
          ? item
          : {
              ...item,
              turns: item.turns.map((entry) =>
                entry.id !== turnId
                  ? entry
                  : {
                      ...entry,
                      ...(typeof patch === "function" ? patch(entry) : patch),
                    },
              ),
            },
      ),
    );

  const submit = async (event?: FormEvent, questionOverride?: string) => {
    event?.preventDefault();
    const question = (questionOverride ?? draft).trim();
    if (!question || busy) return;
    if (question.length > 12000) {
      setToast("Keep your question under 12,000 characters.");
      return;
    }
    const id = uid(),
      conversationId = active.id;
    const requestMessages: ChatMessage[] = active.turns
      .filter((entry) => entry.status === "ready")
      .flatMap((entry) => [
        { role: "user" as const, content: entry.question },
        { role: "assistant" as const, content: entry.answer },
      ]);
    requestMessages.push({ role: "user", content: question });
    const entry: Turn = {
      id,
      question,
      answer: "",
      evidence: [],
      status: mode === "sample" ? "ready" : "loading",
      sample: mode === "sample",
    };
    if (mode === "sample") {
      const match = findSample(question);
      const followup = sampleFollowup(question, latestTurn?.question);
      Object.assign(
        entry,
        match || followup
          ? {
              answer: match?.answer || followup!.answer,
              evidence: match?.evidence || followup!.evidence,
            }
          : {
              answer:
                "This walkthrough contains three curated example conversations. It cannot generate an answer to this question. Choose an example below, or switch to the local backend to ask your own question.",
              evidence: [],
            },
      );
    }
    setConversations((current) =>
      current.map((item) =>
        item.id === conversationId
          ? {
              ...item,
              title: item.turns.length ? item.title : question,
              turns: [...item.turns, entry],
            }
          : item,
      ),
    );
    setDraft("");
    setFocusedTurnId(id);
    setSelectedCitation("S1");
    changeParams({ mobile: undefined, panel: "sources" });
    setTimeout(
      () =>
        latestQuestionRef.current?.scrollIntoView({
          block: "start",
          behavior: "auto",
        }),
      30,
    );
    if (mode === "sample") return;
    const abort = new AbortController();
    controller.current = abort;
    try {
      await streamChat(
        requestMessages,
        (event) => {
          if (event.type === "evidence")
            patchTurn(conversationId, id, {
              evidence: event.evidence,
              retrieval: event.retrieval_s,
            });
          if (event.type === "token")
            patchTurn(conversationId, id, (current) => ({
              answer: current.answer + event.content,
              status: "streaming",
            }));
          if (event.type === "done")
            patchTurn(conversationId, id, {
              answer: event.answer,
              evidence: event.evidence,
              timing: event.timing,
              usage: event.usage,
              limited: event.done_reason === "length",
              status: "ready",
            });
        },
        abort.signal,
      );
    } catch (error) {
      patchTurn(
        conversationId,
        id,
        abort.signal.aborted
          ? { status: "stopped" }
          : {
              status: "error",
              error:
                error instanceof Error
                  ? error.message
                  : "Could not reach the local API. Check the server and try again.",
            },
      );
    } finally {
      if (controller.current === abort) controller.current = null;
    }
  };

  const inspect = (entry: Turn, citation: string) => {
    setFocusedTurnId(entry.id);
    setSelectedCitation(citation);
    changeParams({ panel: "sources", mobile: "evidence" });
  };
  const copy = async (entry: Turn) => {
    try {
      await navigator.clipboard.writeText(entry.answer);
      setCopiedId(entry.id);
      setToast("Answer copied.");
    } catch {
      setToast("Clipboard is unavailable. Select the answer text to copy it.");
    }
  };
  const exportConversation = () => {
    if (active.turns.some((turn) =>
      turn.evidence.some((source) => /^P\d+$/.test(source.citation)),
    )) {
      setToast("Export is unavailable for conversations with patient-experience citations.");
      return;
    }
    const markdown =
      `# TrustMedAI conversation\n\nResearch prototype; not medical advice.\n${mode === "sample" ? "Curated sample walkthrough; no model run.\n" : "Local backend output; medical correctness has not been validated.\n"}\n` +
      active.turns
        .map(
          (entry) =>
            `## ${entry.question}\n\n${entry.answer || "(No answer)"}\n\nState: ${entry.status}\n\n` +
            entry.evidence
              .map(
                (source) =>
                  `### [${source.citation}] ${source.title || "Untitled source"}\n${source.url || "No URL supplied"}\n\n> ${source.text.replace(/\n/g, "\n> ")}\n\nPassage: ${source.chunk_id}\n`,
              )
              .join("\n"),
        )
        .join("\n");
    const url = URL.createObjectURL(
      new Blob([markdown], { type: "text/markdown;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "trustmed-conversation.md";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setToast("Conversation exported.");
  };

  const allSources = [
    ...new Map(
      (mode === "sample"
        ? samples.flatMap((item) => item.evidence)
        : active.turns.flatMap((entry) => entry.evidence)
      ).map((source) => [source.chunk_id, source]),
    ).values(),
  ];
  const search = params.get("q") || "";
  const sourceType = params.get("type") || "all";
  const filteredSources = allSources.filter(
    (source) =>
      (sourceType === "all" || sourceType === "medical") &&
      `${source.title} ${source.text} ${sourceDomain(source.url)}`
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  const librarySelected =
    filteredSources.find((source) => source.chunk_id === librarySource) ||
    filteredSources[0];

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to workspace
      </a>
      <header className="topbar">
        <button
          ref={menuTriggerRef}
          className="icon-button mobile-menu"
          aria-expanded={menuOpen}
          aria-label="Open navigation and conversations"
          onClick={() => setMenuOpen(true)}
        >
          <Menu size={21} />
        </button>
        <a
          href="?"
          className="brand-link"
          onClick={(event) => {
            event.preventDefault();
            navigate("ask");
          }}
        >
          <Brand />
        </a>
        <span className="workspace-label">Evidence workspace</span>
        <nav className="topnav" aria-label="Main navigation">
          {(
            [
              { id: "ask", label: "Ask" },
              { id: "sources", label: "Sources" },
              { id: "pipeline", label: "Pipeline preview" },
            ] as const
          ).map((item) => (
            <a
              key={item.id}
              href={item.id === "ask" ? "?" : `?view=${item.id}`}
              aria-current={view === item.id ? "page" : undefined}
              onClick={(event) => {
                event.preventDefault();
                navigate(item.id);
              }}
            >
              {item.label}
            </a>
          ))}
        </nav>
        <div className="topbar-end">
          <label className="mode-picker">
            <FlaskConical size={15} aria-hidden="true" />
            <span className="sr-only">Response mode</span>
            <select
              aria-label="Response mode"
              value={mode}
              disabled={busy}
              onChange={(event) => newConversation(event.target.value as Mode)}
            >
              <option value="sample">Sample mode</option>
              <option value="live">Local backend</option>
            </select>
            <ChevronDown size={13} aria-hidden="true" />
          </label>
          <button
            className="icon-button about-button"
            onClick={() => navigate("about")}
            aria-label="About TrustMedAI"
          >
            <Info size={19} />
          </button>
        </div>
      </header>

      {menuOpen && (
        <button
          className="menu-scrim"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <aside
        ref={sidebarRef}
        className={`sidebar ${menuOpen ? "is-open" : ""}`}
        role={menuOpen ? "dialog" : undefined}
        aria-modal={menuOpen || undefined}
        aria-label="Conversations"
      >
        <div className="sidebar-mobile-heading">
          <Brand />
          <button
            className="icon-button"
            aria-label="Close navigation"
            onClick={() => setMenuOpen(false)}
          >
            <X size={20} />
          </button>
        </div>
        <button
          className="new-conversation"
          onClick={() => newConversation()}
          disabled={busy}
        >
          <Plus size={17} />
          New conversation<span className="key-hint">↵</span>
        </button>
        <nav className="mobile-nav" aria-label="Mobile navigation">
          {(["ask", "sources", "pipeline", "about"] as View[]).map((item) => (
            <button
              key={item}
              onClick={() => navigate(item)}
              aria-current={view === item ? "page" : undefined}
            >
              {item === "ask"
                ? "Ask"
                : item === "sources"
                  ? "Sources"
                  : item === "pipeline"
                    ? "Pipeline preview"
                    : "About"}
            </button>
          ))}
        </nav>
        <div className="sidebar-group">
          <h2>Conversations</h2>
          <div className="conversation-list">
            {conversations.map((item) => (
              <button
                key={item.id}
                className={`conversation-item ${item.id === activeId && view === "ask" ? "active" : ""}`}
                title={item.title}
                disabled={busy}
                onClick={() => {
                  setActiveId(item.id);
                  setFocusedTurnId(item.turns.at(-1)?.id || "");
                  setSelectedCitation("S1");
                  setDraft("");
                  navigate("ask");
                }}
              >
                <MessageSquare size={15} aria-hidden="true" />
                <span>{item.title}</span>
              </button>
            ))}
          </div>
          <p className="session-note">Kept in this tab only.</p>
        </div>
        <div className="sidebar-group sample-group">
          <h2>Explore an example</h2>
          {samples.map((sample) => (
            <button
              className="example-item"
              key={sample.id}
              title={sample.title}
              aria-label={`${sample.topic}: ${sample.title}`}
              onClick={() => openSample(sample)}
              disabled={busy}
            >
              <span>{sample.topic}</span>
              <span>
                {sample.id === "a1c"
                  ? "A1C test"
                  : sample.id === "metformin"
                    ? "Metformin"
                    : "Type 2 diabetes"}
              </span>
              <ChevronRight size={14} aria-hidden="true" />
            </button>
          ))}
        </div>
        <div className="sidebar-bottom">
          <div className="scope-label">
            <BookOpen size={16} aria-hidden="true" />
            <span>Diabetes-first corpus</span>
          </div>
          <p>
            A research project for
            <br />
            CSE 573 at Arizona State.
          </p>
          <button className="text-button" onClick={() => navigate("about")}>
            About this project
            <ChevronRight size={14} aria-hidden="true" />
          </button>
        </div>
      </aside>

      <main
        id="main-content"
        className={`main-sheet view-${view}`}
        tabIndex={-1}
      >
        {view === "ask" && (
          <>
            <div className="workspace-heading">
              <div>
                <h1>Ask with evidence</h1>
                <p>Medical information, with the source in view.</p>
              </div>
              <button
                className="button secondary export-button"
                onClick={exportConversation}
                disabled={!active.turns.length || busy}
              >
                <ArrowDownToLine size={15} aria-hidden="true" />
                <span>Export</span>
              </button>
            </div>
            <div className={`mode-notice ${mode === "live" ? "live" : ""}`}>
              <FlaskConical size={15} aria-hidden="true" />
              <p>
                {mode === "sample" ? (
                  <>
                    <strong>Sample walkthrough.</strong> Curated answers and
                    passages. No model is running.
                  </>
                ) : (
                  <>
                    <strong>
                      {health === "checking"
                        ? "Checking local backend."
                        : health === "online"
                          ? "Local backend connected."
                          : "Local backend unavailable."}
                    </strong>{" "}
                    {health === "online"
                      ? "Responses are generated locally and may contain errors."
                      : "Start the Python API and Ollama to ask a live question."}
                  </>
                )}
              </p>
              {mode === "sample" && (
                <button
                  className="text-button"
                  onClick={() => navigate("pipeline")}
                >
                  See the proposal
                  <ChevronRight size={13} aria-hidden="true" />
                </button>
              )}
            </div>
            <div className="mobile-pane-tabs">
              <button
                className={!mobileEvidence ? "active" : ""}
                onClick={() => changeParams({ mobile: undefined })}
              >
                Conversation
              </button>
              <button
                className={mobileEvidence ? "active" : ""}
                onClick={() => changeParams({ mobile: "evidence" })}
              >
                Evidence{sources.length > 0 && <span>{sources.length}</span>}
              </button>
            </div>
            <div
              className={`research-workspace ${mobileEvidence ? "show-evidence" : ""}`}
            >
              <section
                className="conversation-pane"
                aria-label="Medical information conversation"
              >
                <div className="conversation-scroll">
                  {!active.turns.length ? (
                    <div className="new-state">
                      <div className="new-state-mark">
                        <BookOpen
                          size={29}
                          strokeWidth={1.4}
                          aria-hidden="true"
                        />
                      </div>
                      <h2>What would you like to understand?</h2>
                      <p>
                        Begin with a question about a condition, medication, or
                        test.
                      </p>
                      <div className="starter-list">
                        {samples.map((sample) => (
                          <button
                            key={sample.id}
                            onClick={() =>
                              mode === "sample"
                                ? openSample(sample)
                                : setDraft(sample.question)
                            }
                          >
                            <span className="topic-label">{sample.topic}</span>
                            <span>{sample.question}</span>
                            <ChevronRight size={15} aria-hidden="true" />
                          </button>
                        ))}
                      </div>
                    </div>
                  ) : (
                    active.turns.map((entry, index) => (
                      <div
                        className="turn"
                        key={entry.id}
                        ref={
                          index === active.turns.length - 1
                            ? latestQuestionRef
                            : undefined
                        }
                      >
                        <p className="question-text">{entry.question}</p>
                        <div className="question-meta">
                          <span>
                            {entry.sample
                              ? "Sample conversation"
                              : "Your question"}
                          </span>
                        </div>
                        <div className="answer-heading">
                          <span className="answer-mark">
                            <Brand />
                          </span>
                          <strong>TrustMedAI</strong>
                          <span>
                            {entry.status === "loading"
                              ? "Retrieving"
                              : entry.status === "streaming"
                                ? "Writing"
                                : entry.sample
                                  ? "Sample answer"
                                  : "Research answer"}
                          </span>
                        </div>
                        {entry.answer && (
                          <Answer
                            text={entry.answer}
                            evidence={entry.evidence}
                            onCitation={(citation) => inspect(entry, citation)}
                          />
                        )}
                        {["loading", "streaming"].includes(entry.status) && (
                          <div className="stream-status" role="status">
                            <LoaderCircle
                              size={15}
                              className="spinner"
                              aria-hidden="true"
                            />
                            {entry.status === "streaming"
                              ? "Generating from retrieved passages…"
                              : entry.evidence.length
                                ? "Evidence retrieved. Waiting for the local model…"
                                : "Searching the corpus…"}
                            {!entry.answer && (
                              <div className="loading-lines" aria-hidden="true">
                                <span />
                                <span />
                                <span />
                              </div>
                            )}
                          </div>
                        )}
                        {entry.status === "error" && (
                          <div className="inline-error" role="alert">
                            <Info size={17} aria-hidden="true" />
                            <div>
                              <p>{entry.error}</p>
                              <button
                                className="text-button"
                                onClick={() => {
                                  setDraft(entry.question);
                                  draftRef.current?.focus();
                                }}
                              >
                                Edit and retry
                                <RotateCcw size={13} aria-hidden="true" />
                              </button>
                            </div>
                          </div>
                        )}
                        {entry.status === "stopped" && (
                          <div className="quiet-note">
                            <Square size={13} aria-hidden="true" />
                            <p>
                              Stopped displaying the response. The local model
                              may still be finishing the request.
                            </p>
                          </div>
                        )}
                        {entry.limited && (
                          <p className="quiet-note">
                            Response limit reached. This answer may be
                            incomplete.
                          </p>
                        )}
                        {entry.status === "ready" && (
                          <>
                            <span className="sr-only" role="status">
                              Response complete.
                            </span>
                            <div className="answer-evidence-line">
                              <BookOpen size={15} aria-hidden="true" />
                              <button
                                className="text-button"
                                onClick={() => {
                                  setFocusedTurnId(entry.id);
                                  changeParams({
                                    panel: "sources",
                                    mobile: "evidence",
                                  });
                                }}
                              >
                                {entry.evidence.length
                                  ? `${entry.evidence.length} ${entry.evidence.length === 1 ? "passage" : "passages"} available`
                                  : "No supporting passages returned"}
                              </button>
                              <span>Verification unavailable</span>
                            </div>
                            <div className="answer-actions">
                              <button
                                className="icon-label"
                                onClick={() => copy(entry)}
                              >
                                {copiedId === entry.id ? (
                                  <Check size={15} />
                                ) : (
                                  <Copy size={15} />
                                )}
                                Copy answer
                              </button>
                              <button
                                className="icon-label"
                                onClick={() => {
                                  setFocusedTurnId(entry.id);
                                  changeParams({
                                    panel: "research",
                                    mobile: "evidence",
                                  });
                                }}
                              >
                                <GitBranch size={15} />
                                Research details
                              </button>
                            </div>
                          </>
                        )}
                        {entry.sample && entry.evidence.length === 0 && (
                          <div className="inline-examples">
                            {samples.map((sample) => (
                              <button
                                className="button secondary"
                                key={sample.id}
                                onClick={() => openSample(sample)}
                              >
                                {sample.topic} example
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    ))
                  )}
                  {selectedSample && !busy && (
                    <div className="followup">
                      <span>Keep exploring</span>
                      <button
                        onClick={() =>
                          submit(undefined, selectedSample.followup)
                        }
                      >
                        {selectedSample.id === "a1c"
                          ? "Compare with a glucose reading"
                          : selectedSample.id === "metformin"
                            ? "Ask about a personal dose"
                            : "Ask about a personal diagnosis"}
                        <ChevronRight size={15} aria-hidden="true" />
                      </button>
                    </div>
                  )}
                </div>
                <div className="composer-wrap">
                  <form className="composer" onSubmit={submit}>
                    <label htmlFor="question">
                      {active.turns.length
                        ? "Ask a follow-up"
                        : "Your medical question"}
                    </label>
                    <div className="composer-field">
                      <textarea
                        ref={draftRef}
                        id="question"
                        rows={2}
                        value={draft}
                        onChange={(event) => setDraft(event.target.value)}
                        placeholder={
                          mode === "sample"
                            ? "Try one of the sample questions, or explore the live backend…"
                            : "Ask about a condition, medication, or test…"
                        }
                        maxLength={12000}
                        disabled={busy}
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
                      <div className="composer-bottom">
                        <span>
                          <ShieldCheck size={14} aria-hidden="true" />
                          Avoid personal or identifying information.
                        </span>
                        {busy ? (
                          <button
                            type="button"
                            className="send-button stop"
                            onClick={() => controller.current?.abort()}
                            aria-label="Stop receiving response"
                          >
                            <Square size={15} fill="currentColor" />
                          </button>
                        ) : (
                          <button
                            type="submit"
                            className="send-button"
                            disabled={!draft.trim()}
                            aria-label="Send question"
                          >
                            <ArrowUp size={19} />
                          </button>
                        )}
                      </div>
                    </div>
                  </form>
                  <p className="composer-footnote">
                    Research prototype. General information only; not a
                    diagnosis or treatment plan.
                  </p>
                </div>
              </section>
              <aside className="evidence-pane" aria-label="Answer evidence">
                <nav className="evidence-tabs" aria-label="Evidence views">
                  {(
                    [
                      { id: "sources", label: "Sources" },
                      { id: "research", label: "Details" },
                      { id: "experiences", label: "Experiences" },
                    ] as const
                  ).map((item) => (
                    <button
                      key={item.id}
                      className={panel === item.id ? "active" : ""}
                      aria-pressed={panel === item.id}
                      onClick={() => changeParams({ panel: item.id })}
                    >
                      {item.label}
                      {item.id === "sources" && (
                        <span className="tab-count">{sources.length}</span>
                      )}
                    </button>
                  ))}
                </nav>
                <div className="evidence-body">
                  {panel === "sources" ? (
                    <EvidenceReader
                      sources={sources}
                      selected={selectedCitation}
                      onSelect={setSelectedCitation}
                      sample={turn?.sample ?? true}
                      busy={
                        !!turn && ["loading", "streaming"].includes(turn.status)
                      }
                    />
                  ) : panel === "research" ? (
                    <ResearchDetails turn={turn} />
                  ) : (
                    <div className="experience-state">
                      <BookOpen
                        size={24}
                        strokeWidth={1.4}
                        aria-hidden="true"
                      />
                      <h2>Patient experiences</h2>
                      <p>
                        This separate evidence channel is part of the proposal.
                        No patient-experience corpus is connected yet.
                      </p>
                      <div className="quiet-note">
                        <Info size={16} aria-hidden="true" />
                        <p>
                          Personal stories will be labeled anecdotal and will
                          not establish clinical claim scores.
                        </p>
                      </div>
                      <button
                        className="button secondary"
                        onClick={() => navigate("pipeline")}
                      >
                        Open pipeline preview
                      </button>
                    </div>
                  )}
                </div>
                <div className="evidence-footer">
                  <ShieldCheck size={16} aria-hidden="true" />
                  <span>Inspect the source. Keep the context.</span>
                </div>
              </aside>
            </div>
          </>
        )}

        {view === "sources" && (
          <div className="source-library">
            <div className="page-heading">
              <h1>Source library</h1>
              <p>
                {mode === "sample"
                  ? "The source material used in the sample walkthroughs."
                  : "Passages retrieved in the current conversation."}
              </p>
            </div>
            <div className="library-toolbar">
              <label className="search-input">
                <Search size={17} aria-hidden="true" />
                <span className="sr-only">Search sources</span>
                <input
                  value={search}
                  onChange={(event) =>
                    changeParams({ q: event.target.value || undefined })
                  }
                  placeholder="Search titles and passages"
                />
              </label>
              <label className="filter-select">
                <span className="sr-only">Evidence channel</span>
                <select
                  value={sourceType}
                  onChange={(event) =>
                    changeParams({
                      type:
                        event.target.value === "all"
                          ? undefined
                          : event.target.value,
                    })
                  }
                >
                  <option value="all">All evidence</option>
                  <option value="medical">Medical sources</option>
                  <option value="experience">Patient experiences</option>
                </select>
              </label>
              <span className="result-count">
                {filteredSources.length}{" "}
                {filteredSources.length === 1 ? "passage" : "passages"}
              </span>
            </div>
            {mode === "sample" && (
              <p className="library-note">
                <FlaskConical size={15} aria-hidden="true" />
                {sampleSourceNote}
              </p>
            )}
            <div className="library-grid">
              <section className="library-list" aria-label="Source results">
                {filteredSources.length ? (
                  filteredSources.map((source) => (
                    <button
                      className={`library-item ${librarySelected?.chunk_id === source.chunk_id ? "selected" : ""}`}
                      onClick={() => setLibrarySource(source.chunk_id)}
                      key={source.chunk_id}
                    >
                      <span className="library-item-icon">
                        <BookOpen
                          size={20}
                          strokeWidth={1.5}
                          aria-hidden="true"
                        />
                      </span>
                      <span>
                        <strong>{source.title || "Untitled source"}</strong>
                        <span>{sourceDomain(source.url)}</span>
                        <small>
                          {source.section_title || "Section not supplied"}
                        </small>
                      </span>
                      <ChevronRight size={16} aria-hidden="true" />
                    </button>
                  ))
                ) : (
                  <div className="library-empty">
                    <Search size={26} strokeWidth={1.4} aria-hidden="true" />
                    <h2>
                      {sourceType === "experience"
                        ? "No patient experiences yet"
                        : "No matching passages"}
                    </h2>
                    <p>
                      {sourceType === "experience"
                        ? "This planned corpus has not been connected."
                        : search
                          ? "Try another search, or clear your filters."
                          : "Ask a live question to retrieve source passages."}
                    </p>
                    {search && (
                      <button
                        className="button secondary"
                        onClick={() =>
                          changeParams({ q: undefined, type: undefined })
                        }
                      >
                        Clear filters
                      </button>
                    )}
                  </div>
                )}
              </section>
              {librarySelected && (
                <div className="library-reader">
                  <SourcePassage
                    source={librarySelected}
                    sample={mode === "sample"}
                  />
                </div>
              )}
            </div>
          </div>
        )}

        {view === "pipeline" && <PipelinePreview />}
        {view === "about" && (
          <div className="about-page">
            <div className="page-heading">
              <h1>A clearer path to evidence</h1>
              <p>
                TrustMedAI is a medical information retrieval research project.
              </p>
            </div>
            <div className="about-intro">
              <Brand />
              <p>
                We study whether source-aware retrieval, explicit rules, and
                claim verification can make medical answers better grounded and
                more transparent.
              </p>
              <p>
                The first domain is diabetes. The prototype is for research and
                demonstration, with medical evidence kept in view.
              </p>
            </div>
            <div className="about-columns">
              <section>
                <h2>What you can do now</h2>
                <ul>
                  <li>Explore curated questions and their source passages.</li>
                  <li>Connect to the existing loopback-only chat API.</li>
                  <li>Read cited evidence and continue a conversation.</li>
                  <li>Export your conversation as editable Markdown.</li>
                </ul>
              </section>
              <section>
                <h2>What is still proposed</h2>
                <ul>
                  <li>Connect Drug, Clinical and Lab evidence analysis to chat.</li>
                  <li>A separate patient-experience evidence channel.</li>
                  <li>Evidence aggregation and a calibrated TrustScore.</li>
                  <li>Claim-level verification and conflict handling.</li>
                </ul>
                <button
                  className="text-button"
                  onClick={() => navigate("pipeline")}
                >
                  Pipeline preview
                  <ChevronRight size={15} aria-hidden="true" />
                </button>
              </section>
            </div>
            <section className="about-privacy">
              <h2>Your session stays in this tab</h2>
              <p>
                Conversation state is held in browser memory and clears on
                reload. Sample mode makes no chat API calls. In local mode, your
                question and conversation context are sent to the local backend.
                There are no patient records, accounts, or persistent
                server-side history.
              </p>
            </section>
            <div className="quiet-note">
              <Info size={17} aria-hidden="true" />
              <p>
                Generated answers can contain unsupported claims. Citations are
                available to inspect, but the chat API does not perform claim
                verification or calculate a TrustScore.
              </p>
            </div>
            <footer className="about-footer">
              <span>CSE 573 Semantic Web Mining / Fall 2026</span>
              <a
                href="https://github.com/sanskarsri26/Trustmed-AI"
                target="_blank"
                rel="noopener noreferrer"
              >
                Project repository
              </a>
            </footer>
          </div>
        )}
      </main>
      {toast && (
        <div className="toast" role="status">
          <Info size={16} aria-hidden="true" />
          {toast}
        </div>
      )}
    </div>
  );
}
