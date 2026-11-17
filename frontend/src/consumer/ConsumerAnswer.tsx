import { Fragment, type ReactNode } from "react";
import type { Evidence } from "../lib/api";

type ConsumerAnswerProps = {
  text: string;
  evidence: Evidence[];
  sourcePrefix: string;
  onSourceSelect: (citation: string) => void;
};

export default function ConsumerAnswer({
  text,
  evidence,
  sourcePrefix,
  onSourceSelect,
}: ConsumerAnswerProps) {
  const citations = new Set(evidence.map((source) => source.citation));

  const inline = (value: string): ReactNode[] =>
    value.split(/(\*\*[^*]+\*\*|\[[SEP]\d+\])/g).map((part, index) => {
      if (part.startsWith("**") && part.endsWith("**")) {
        return <strong key={index}>{inline(part.slice(2, -2))}</strong>;
      }
      if (/^\[[SEP]\d+\]$/.test(part)) {
        const citation = part.slice(1, -1);
        return citations.has(citation) ? (
          <a
            className="consumer-citation"
            href={`#${sourcePrefix}-${citation}`}
            aria-label={`Read source ${citation}`}
            onClick={(event) => {
              event.preventDefault();
              onSourceSelect(citation);
            }}
            key={index}
          >
            {citation}
          </a>
        ) : (
          <span
            className="consumer-missing-citation"
            title="No matching source passage was returned"
            key={index}
          >
            {part} (source unavailable)
          </span>
        );
      }
      return <Fragment key={index}>{part}</Fragment>;
    });

  return (
    <div className="consumer-answer">
      {text
        .split(/\r?\n\s*\r?\n/)
        .filter((block) => block.trim())
        .map((block, index) => {
          const lines = block.split(/\r?\n/);
          return lines.every((line) => /^[-*] /.test(line)) ? (
            <ul key={index}>
              {lines.map((line, row) => (
                <li key={row}>{inline(line.slice(2))}</li>
              ))}
            </ul>
          ) : (
            <p key={index}>{inline(block)}</p>
          );
        })}
    </div>
  );
}
