import { useId } from "react";
import EvidenceStrength, { formatV2, validBreakdown } from "./EvidenceStrength";
import { displayTrustScore } from "./trustScore";

function point(angle: number, radius = 62) {
  const radians = (angle * Math.PI) / 180;
  return {
    x: 80 + radius * Math.cos(radians),
    y: 80 - radius * Math.sin(radians),
  };
}

export default function TrustMeter({
  score,
  illustrative = false,
  pending = false,
}: {
  score?: unknown;
  illustrative?: boolean;
  pending?: boolean;
}) {
  const id = useId();
  const v2 = !pending && validBreakdown(score) ? score : null;
  const parsed = displayTrustScore(score);
  const value = v2
    ? v2.overall_score === null ? null : Math.min(10, Math.max(0, v2.overall_score / 10))
    : pending ? null : parsed.value;
  const label = pending
    ? "Awaiting response"
    : v2 ? formatV2(v2.overall_score)
    : parsed.status === "pending"
      ? "Awaiting calibration"
      : parsed.status === "not_applicable"
        ? "Not applicable"
        : value === null
          ? "Not provided"
          : `${value.toFixed(1)} / 10`;
  const needle = value === null ? null : point(180 - value * 18, 43);
  const description = pending
    ? "No score is available while the answer is being prepared."
    : v2 ? "Experimental evidence strength. This score does not estimate medical safety or treatment effectiveness."
    : illustrative
      ? "Illustrative sample value; not calculated from this answer."
      : value !== null
        ? "Evidence strength supplied by the backend; not medical risk or certainty."
        : parsed.status === "pending"
          ? "A score will be available after backend calibration."
          : parsed.status === "not_applicable"
            ? "No factual answer was verified, so a numeric score is not shown."
            : "This response does not include a TrustScore.";

  return (
    <section
      className={`consumer-trust ${value === null ? "is-unscored" : ""}`}
      aria-label={v2 ? "Overall Evidence TrustScore" : "Response TrustScore"}
    >
      <svg
        className="consumer-trust-gauge"
        viewBox="0 0 160 108"
        role="img"
        aria-label={`TrustScore: ${label}${illustrative && value !== null ? ", illustrative sample" : ""}`}
      >
        {v2 && value !== null && <defs>
          <mask id={`fill-${id}`} maskUnits="userSpaceOnUse" x="0" y="0" width="160" height="108">
            <path d="M 18 80 A 62 62 0 0 1 142 80" fill="none" stroke="white"
              strokeWidth="14" pathLength="10" strokeDasharray={`${value} 10`} />
          </mask>
        </defs>}
        {[0, 1, 2, 3, 4].map((index) => {
          const start = point(178 - index * 36);
          const end = point(146 - index * 36);
          const arc = `M ${start.x} ${start.y} A 62 62 0 0 1 ${end.x} ${end.y}`;
          return <g key={index}>
            {v2 && value !== null && <path d={arc} stroke="currentColor" opacity=".13" fill="none" strokeWidth="11" />}
            <path
              mask={v2 && value !== null ? `url(#fill-${id})` : undefined}
              className={`consumer-trust-segment segment-${index + 1}`}
              d={arc}
              fill="none"
              strokeWidth="11"
            />
          </g>;
        })}
        <text x="10" y="104" textAnchor="start">
          0
        </text>
        <text x="80" y="10" textAnchor="middle">
          5
        </text>
        <text x="150" y="104" textAnchor="end">
          10
        </text>
        {needle && (
          <>
            <path
              className="consumer-trust-needle"
              d={`M 80 80 L ${needle.x} ${needle.y}`}
              strokeWidth="3"
              strokeLinecap="round"
            />
            <circle className="consumer-trust-pivot" cx="80" cy="80" r="5" />
          </>
        )}
      </svg>
      <div className="consumer-trust-copy">
        <div className="consumer-trust-label">
          {v2 ? "Overall Evidence TrustScore" : "Evidence TrustScore"}
          {illustrative && value !== null && <span>Sample value</span>}
        </div>
        <div
          className={`consumer-trust-value ${value === null ? "is-missing" : ""}`}
        >
          {label}
        </div>
        <p id={id}>{description}</p>
        {value !== null && (
          <meter
            className="consumer-sr-only"
            min={0}
            max={10}
            value={value}
            aria-label={illustrative ? "Illustrative TrustScore" : "TrustScore"}
            aria-describedby={id}
          >
            {label}
          </meter>
        )}
        {v2 && <EvidenceStrength score={v2} />}
      </div>
    </section>
  );
}
