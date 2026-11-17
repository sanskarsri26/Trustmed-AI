import { Fragment, type ReactNode } from "react";
import type { Evidence } from "../lib/api";

export default function Answer({
  text,
  evidence,
  onCitation,
}: {
  text: string;
  evidence: Evidence[];
  onCitation: (citation: string) => void;
}) {
  const inline = (value: string): ReactNode[] =>
    value.split(/(\*\*[^*]+\*\*|\[[SEP]\d+\])/g).map((part, index) => {
      if (part.startsWith("**"))
        return <strong key={index}>{part.slice(2, -2)}</strong>;
      if (/^\[[SEP]\d+\]$/.test(part)) {
        const citation = part.slice(1, -1);
        return evidence.some((source) => source.citation === citation) ? (
          <button
            className="citation"
            key={index}
            onClick={() => onCitation(citation)}
            aria-label={`Read source ${citation}`}
          >
            {citation}
          </button>
        ) : (
          <span
            className="missing-citation"
            key={index}
            title="No matching source passage was returned"
          >
            {part} (source unavailable)
          </span>
        );
      }
      return <Fragment key={index}>{part}</Fragment>;
    });
  return (
    <div className="answer-prose">
      {text
        .split(/\n\s*\n/)
        .filter(Boolean)
        .map((block, index) => {
          const lines = block.split("\n");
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
