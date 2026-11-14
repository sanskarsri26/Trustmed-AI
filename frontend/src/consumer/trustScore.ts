export type DisplayTrustScore = {
  value: number | null;
  status: "available" | "pending" | "not_applicable" | "unavailable";
};

function inRange(value: unknown, maximum: number): value is number {
  return (
    typeof value === "number" &&
    Number.isFinite(value) &&
    value >= 0 &&
    value <= maximum
  );
}

export function displayTrustScore(raw: unknown): DisplayTrustScore {
  if (inRange(raw, 10)) return { value: raw, status: "available" };
  if (typeof raw !== "object" || raw === null || Array.isArray(raw))
    return { value: null, status: "unavailable" };
  const score = raw as Record<string, unknown>;
  if (score.status === "CALIBRATION_PENDING")
    return { value: null, status: "pending" };
  if (score.status === "NO_FACTUAL_CLAIMS" || score.status === "NOT_APPLICABLE")
    return { value: null, status: "not_applicable" };
  if (score.status === "CALIBRATED" && inRange(score.score_0_10, 10)) {
    return { value: score.score_0_10, status: "available" };
  }
  return { value: null, status: "unavailable" };
}
