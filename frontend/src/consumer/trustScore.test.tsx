import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { displayTrustScore } from "./trustScore";
import TrustMeter from "./TrustMeter";

describe("TrustScore display", () => {
  it.each([0, 7.5, 10])("preserves a direct 0-10 score of %s", (value) => {
    expect(displayTrustScore(value)).toEqual({ value, status: "available" });
  });
  it("reads the explicit calibrated 0-10 contract", () => {
    expect(
      displayTrustScore({ status: "CALIBRATED", score_0_10: 8.6 }),
    ).toEqual({ value: 8.6, status: "available" });
    expect(displayTrustScore({ status: "CALIBRATED", score_0_10: 0 })).toEqual(
      { value: 0, status: "available" },
    );
    expect(
      displayTrustScore({ status: "CALIBRATED", score_0_10: 10 }),
    ).toEqual({ value: 10, status: "available" });
  });
  it.each([
    null,
    undefined,
    "7.5",
    -1,
    11,
    NaN,
    Infinity,
    {},
    [],
    { score_0_10: 8.6 },
    { status: "CALIBRATED", score_0_10: 10.1 },
  ])("does not invent a score from %j", (input) => {
    expect(displayTrustScore(input)).toEqual({
      value: null,
      status: "unavailable",
    });
  });
  it("preserves pending and not-applicable states instead of showing zero", () => {
    expect(
      displayTrustScore({ status: "CALIBRATION_PENDING", score_0_10: null }),
    ).toEqual({ value: null, status: "pending" });
    expect(
      displayTrustScore({ status: "NO_FACTUAL_CLAIMS", score_0_10: null }),
    ).toEqual({ value: null, status: "not_applicable" });
  });
  it("shows a real zero with a meter and a missing value without one", () => {
    const zero = renderToStaticMarkup(<TrustMeter score={0} />);
    expect(zero).toContain("0.0 / 10");
    expect(zero).toContain("<meter");
    expect(zero).toContain('value="0"');
    const absent = renderToStaticMarkup(<TrustMeter />);
    expect(absent).toContain("Not provided");
    expect(absent).not.toContain("<meter");
    expect(absent).not.toContain("consumer-trust-needle");
    const gap = renderToStaticMarkup(
      <TrustMeter score={{ status: "NOT_APPLICABLE", score_0_10: null }} />,
    );
    expect(gap).toContain("Evidence TrustScore");
    expect(gap).toContain("Not applicable");
    expect(gap).not.toContain("<meter");
  });
  it("labels sample values as illustrative and hides premature scores", () => {
    const sample = renderToStaticMarkup(
      <TrustMeter score={7.5} illustrative />,
    );
    expect(sample).toContain("Sample value");
    expect(sample).toContain("not calculated from this answer");
    const waiting = renderToStaticMarkup(<TrustMeter score={7.5} pending />);
    expect(waiting).toContain("Awaiting response");
    expect(waiting).not.toContain("<meter");
  });
  it("displays versioned patient-only and abstention scores on the correct scale", () => {
    const score = { score_version: "v2", overall_score: 10, clinical_score: null,
      patient_score: 10, clinical_share: 0, patient_share: 1, unsupported_share: 0,
      relevance: "ABSTENTION", patient_status: "SUPPORTED", claims: [], scoring_notes: [] };
    const html = renderToStaticMarkup(<TrustMeter score={score} />);
    expect(html).toContain("Overall Evidence TrustScore");
    expect(html).toContain("1.00/10");
    expect(html).toContain('stroke-dasharray="1 10"');
    expect(html).toContain("<details>");
    const gap = renderToStaticMarkup(<TrustMeter score={{...score, overall_score: null, patient_score: null}} />);
    expect(gap).toContain("Not scored");
    expect(gap).not.toContain("<meter");
    expect(gap).not.toContain("0.00/10");
    for (const input of [undefined, -1, 101]) {
      expect(renderToStaticMarkup(<TrustMeter score={{...score, overall_score: input}} />)).not.toContain("<meter");
    }
  });
  it.each([[89.42,"8.94"], [84.76,"8.48"], [58.85,"5.89"], [57.25,"5.73"], [51.33,"5.13"], [0,"0.00"], [100,"10.00"]])(
    "renders %s with proportional fill and display-only rounding", (input, expected) => {
      const score = { score_version: "v2", overall_score: input, clinical_score: 85.78, patient_score: 10,
        clinical_share: 0.8, patient_share: 0.2, unsupported_share: 0, relevance: "ANSWER_RELEVANT",
        patient_status: "SUPPORTED", claims: [], scoring_notes: [] };
      const html = renderToStaticMarkup(<TrustMeter score={score} />);
      expect(html).toContain(`${expected}/10`);
      expect(html).toContain(`stroke-dasharray="${Number(input) / 10} 10"`);
      expect(html).toContain("8.58/10");
      expect(html).toContain("80%");
      expect(html).toContain("20%");
    });
});
