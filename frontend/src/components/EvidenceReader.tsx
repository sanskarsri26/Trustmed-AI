import {
  BookOpen,
  ChevronDown,
  ExternalLink,
  FileText,
  Info,
  Search,
} from "lucide-react";
import type { Evidence } from "../lib/api";
import { safeSourceUrl } from "../lib/api";

export function sourceDomain(url: string | null) {
  try {
    return safeSourceUrl(url)
      ? new URL(url!).hostname.replace(/^www\./, "")
      : "Source URL unavailable";
  } catch {
    return "Source URL unavailable";
  }
}

export function SourcePassage({
  source,
  sample = false,
}: {
  source: Evidence;
  sample?: boolean;
}) {
  const url = safeSourceUrl(source.url);
  return (
    <article className="passage-reader">
      <div className="source-publisher">
        <BookOpen size={15} aria-hidden="true" />
        <span>{sourceDomain(source.url)}</span>
        <span className="source-id">{source.citation}</span>
      </div>
      <h3>{source.title || "Untitled source"}</h3>
      {source.section_title && (
        <p className="source-section">{source.section_title}</p>
      )}
      <div className="quote-label">
        {source.citation.startsWith("P") ? "Patient experience (anecdotal)" : "Source passage"}
      </div>
      <blockquote>{source.text}</blockquote>
      <p className="passage-caution">
        <Info size={14} aria-hidden="true" />A retrieved passage is evidence to
        inspect; citation support has not been verified.
      </p>
      {url ? (
        <a
          className="source-link"
          href={url}
          target="_blank"
          rel="noopener noreferrer"
        >
          Open original source
          <ExternalLink size={14} aria-hidden="true" />
        </a>
      ) : (
        <p className="muted small">No safe source link was supplied.</p>
      )}
      <details className="metadata">
        <summary>
          Passage details
          <ChevronDown size={14} aria-hidden="true" />
        </summary>
        <dl>
          <div>
            <dt>Passage ID</dt>
            <dd>{source.chunk_id}</dd>
          </div>
          <div>
            <dt>Document ID</dt>
            <dd>{source.document_id}</dd>
          </div>
          <div>
            <dt>Published / updated</dt>
            <dd>Not supplied</dd>
          </div>
          <div>
            <dt>Evidence type</dt>
            <dd>
              {sample
                ? "Curated MedlinePlus example"
                : "Not supplied by chat API"}
            </dd>
          </div>
          <div>
            <dt>Version / hash</dt>
            <dd>Not supplied</dd>
          </div>
        </dl>
        {sample && (
          <p className="small muted">
            Sample passage IDs belong to this walkthrough, not the runtime
            corpus.
          </p>
        )}
      </details>
    </article>
  );
}

export default function EvidenceReader({
  sources,
  selected,
  onSelect,
  sample,
  busy,
}: {
  sources: Evidence[];
  selected: string;
  onSelect: (id: string) => void;
  sample: boolean;
  busy: boolean;
}) {
  const source =
    sources.find((item) => item.citation === selected) || sources[0];
  return (
    <>
      <div className="evidence-intro">
        <h2>Behind the answer</h2>
        <p>
          {sources.length
            ? `${sources.length} source ${sources.length === 1 ? "passage" : "passages"} to inspect`
            : "The source passages belong here."}
        </p>
      </div>
      {!source ? (
        <div className="evidence-empty">
          <Search size={25} strokeWidth={1.4} aria-hidden="true" />
          <h3>{busy ? "Looking for evidence" : "No passages to inspect"}</h3>
          <p>
            {busy
              ? "Retrieved sources appear here before the answer is generated."
              : "Ask a question or open a sample conversation to explore its sources."}
          </p>
        </div>
      ) : (
        <>
          {sources.length > 1 && (
            <div
              className="source-picker"
              aria-label="Retrieved source passages"
            >
              {sources.map((item) => (
                <button
                  className={
                    item.citation === source.citation
                      ? "source-choice selected"
                      : "source-choice"
                  }
                  key={item.citation}
                  onClick={() => onSelect(item.citation)}
                  aria-pressed={item.citation === source.citation}
                >
                  <span className="source-id">{item.citation}</span>
                  <span>{item.title || "Untitled source"}</span>
                  <FileText size={14} aria-hidden="true" />
                </button>
              ))}
            </div>
          )}
          <SourcePassage source={source} sample={sample} />
        </>
      )}
    </>
  );
}
