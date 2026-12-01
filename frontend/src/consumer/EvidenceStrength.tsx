type Breakdown = {
  score_version: "v2";
  overall_score: number | null;
  clinical_score: number | null;
  patient_score: number | null;
  clinical_share: number;
  patient_share: number;
  unsupported_share: number;
  relevance: string;
  patient_status: string;
  claims: { claim_type: string; sources: { family: string; evidence_id: string; suitability: number; reputation: number }[] }[];
  scoring_notes: string[];
};

function numeric(value: unknown, max: number) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= max;
}

export function validBreakdown(raw: unknown): raw is Breakdown {
  if (!raw || typeof raw !== "object") return false;
  const s = raw as Partial<Breakdown>;
  return s.score_version === "v2" &&
    [s.overall_score, s.clinical_score].every(v => v === null || numeric(v, 100)) &&
    (s.patient_score === null || numeric(s.patient_score, 10)) &&
    [s.clinical_share, s.patient_share, s.unsupported_share].every(v => numeric(v, 1)) &&
    typeof s.relevance === "string" && typeof s.patient_status === "string" &&
    Array.isArray(s.claims) && s.claims.every(c => typeof c?.claim_type === "string" && Array.isArray(c.sources) &&
      c.sources.every(p => typeof p?.family === "string" && typeof p?.evidence_id === "string" &&
        numeric(p.reputation, 1) && numeric(p.suitability, 1))) &&
    Array.isArray(s.scoring_notes) && s.scoring_notes.every(n => typeof n === "string");
}

const decimal = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const formatV2 = (value: number | null) =>
  value === null ? "Not scored" : `${decimal.format(value / 10)}/10`;

export default function EvidenceStrength({ score }: { score: Breakdown }) {
  const percent = (value: number) => `${Math.round(value * 100)}%`;
  const sources = [...new Set(score.claims.flatMap(c => c.sources.map(p =>
    `${p.family} [${p.evidence_id}] · ${c.claim_type.replaceAll("_", " ")} · reputation ${p.reputation.toFixed(2)}, suitability ${p.suitability.toFixed(2)}`)))];
  return <details><summary>How this answer was scored</summary>
        <p>Clinical evidence: {formatV2(score.clinical_score)} · Patient experiences: {formatV2(score.patient_score)}</p>
        <p>Composition: {percent(score.clinical_share)} clinical, {percent(score.patient_share)} anecdotal, {percent(score.unsupported_share)} unsupported.</p>
        <p>Clinical relevance: {score.relevance.toLowerCase().replaceAll("_", " ")}.
          Patient observations: {score.patient_status.toLowerCase().replaceAll("_", " ")}.</p>
        {sources.length > 0 && <>
          <p>Verified clinical sources use policy weights from 0 to 1 for source reputation and fit to the claim.</p>
          <ul>{sources.map(source => <li key={source}>{source}</li>)}</ul>
        </>}
        <p>A verified patient report describes an individual experience. An answer based entirely on these reports can earn up to 1.00/10 under this clinical evidence policy.</p>
        {score.scoring_notes.map(note => <p key={note}>{note}</p>)}
      </details>;
}
