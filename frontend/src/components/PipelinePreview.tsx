import { useId, useState, type KeyboardEvent } from "react";
import { ArrowLeft, ArrowRight, ChevronDown, Info } from "lucide-react";
import "./pipeline.css";

type ScenarioId = "drug" | "clinical" | "lab";
type StageId =
  "routing" | "retrieval" | "aggregation" | "generation" | "verification";

const scenarios: Record<
  ScenarioId,
  {
    label: string;
    question: string;
    concept: string;
    route: string;
    intent: string;
  }
> = {
  drug: {
    label: "Drug",
    question: "What is metformin used for?",
    concept: "Metformin",
    route: "Drug specialist",
    intent: "Medication information",
  },
  clinical: {
    label: "Clinical",
    question: "What is type 2 diabetes?",
    concept: "Type 2 diabetes",
    route: "Clinical specialist",
    intent: "Condition information",
  },
  lab: {
    label: "Lab",
    question: "What does an A1C test measure?",
    concept: "A1C / HbA1c",
    route: "Lab specialist",
    intent: "Laboratory-test information",
  },
};

const stages: {
  id: StageId;
  label: string;
  title: string;
  description: string;
  proposed: string[];
  available: string;
  reference: string;
}[] = [
  {
    id: "routing",
    label: "Query routing",
    title: "Understand the question",
    description:
      "The proposed orchestrator interprets the question, resolves medical concepts and selects the relevant specialist paths.",
    proposed: [
      "Apply input guardrails before the workflow starts.",
      "Normalize terms and preserve unresolved concepts as unknown.",
      "Route to Drug, Clinical or Lab specialists with shared session state.",
    ],
    available:
      "Query understanding, routing and specialist evidence analysis run in the separate query pipeline. The chat endpoint does not return specialist responses or execution traces.",
    reference: "Proposal, Figure 5; Presentation, slide 4",
  },
  {
    id: "retrieval",
    label: "Hybrid retrieval",
    title: "Find the evidence",
    description:
      "Exact terminology, semantic similarity and biomedical relationships offer complementary ways to locate relevant passages.",
    proposed: [
      "Combine lexical, dense-vector and graph retrieval.",
      "Deduplicate passages while retaining source provenance.",
      "Retrieve patient experiences in a separate anecdotal channel when available.",
    ],
    available:
      "The local chat service combines BM25 and dense retrieval. Graph retrieval has a separate project workflow; it is not reported as part of the chat response.",
    reference: "Proposal, section IV.G; Presentation, slide 4",
  },
  {
    id: "aggregation",
    label: "Evidence & TrustScore",
    title: "Compare the sources",
    description:
      "The proposed evidence layer compares independent sources, preserves differences in context and records unresolved conflicts.",
    proposed: [
      "Distinguish independent sources from duplicated evidence.",
      "Compare support and contradiction in the same clinical context.",
      "Compute an evidence index from documented factors, then calibrate against reviewed labels.",
    ],
    available:
      "Chat citations expose retrieved evidence. The local chat service does not return a computed or calibrated TrustScore.",
    reference: "Proposal, section IV.I; Presentation, slide 6",
  },
  {
    id: "generation",
    label: "Grounded answer",
    title: "Write from the evidence",
    description:
      "Retrieved passages form the answer context, with source references kept close to the information they support.",
    proposed: [
      "Use selected evidence, applicable rules and evidence limitations as context.",
      "Keep medical information appropriately qualified.",
      "Hold the final answer for claim verification and output guardrails.",
    ],
    available:
      "The local chat service generates an answer with retrieved context and citations. That answer has not passed the proposal’s independent claim-verification layer.",
    reference: "Proposal, section IV.J; Presentation, slides 4 and 8",
  },
  {
    id: "verification",
    label: "Claim verification",
    title: "Check each factual claim",
    description:
      "The proposed verifier checks whether each claim is supported by its cited passage and applicable to the stated context.",
    proposed: [
      "Check support, polarity, population and dose or unit qualifiers.",
      "Finalize citation coverage after the claim checks.",
      "Qualify unsupported claims or return an evidence-insufficient response.",
    ],
    available:
      "Independent claim verification and final TrustScore are not exposed by the local chat service. This preview does not produce a verification result.",
    reference: "Proposal, section III.J; Presentation, slides 6 and 8",
  },
];

const factors = [
  ["Source reputation", "Authority of the source for the claim"],
  ["Evidence quality", "Evidence type and applicability"],
  ["Source agreement", "Independent supporting source families"],
  ["Recency", "Age of dated evidence"],
  ["Retrieval relevance", "Relevance to the claim and its context"],
  ["Citation coverage", "Citations verified to support the claim"],
  ["Rule evidence count", "Independent support for applicable validated rules"],
  ["Conflict penalty", "Comparable contradictory evidence"],
];

export function PipelinePreview() {
  const [scenarioId, setScenarioId] = useState<ScenarioId>("drug");
  const [stageIndex, setStageIndex] = useState(0);
  const instanceId = useId();
  const scenario = scenarios[scenarioId];
  const stage = stages[stageIndex];

  function selectStage(index: number, focus = false) {
    const next = (index + stages.length) % stages.length;
    setStageIndex(next);
    if (focus) document.getElementById(`${instanceId}-stage-${next}`)?.focus();
  }

  function onStageKeyDown(
    event: KeyboardEvent<HTMLButtonElement>,
    index: number,
  ) {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    if (event.key === "Home") selectStage(0, true);
    else if (event.key === "End") selectStage(stages.length - 1, true);
    else selectStage(index + (event.key === "ArrowRight" ? 1 : -1), true);
  }

  return (
    <div className="pipeline-view">
      <header className="pipeline-heading">
        <h1>Pipeline preview</h1>
        <p>
          Explore how a question would move through the full TrustMedAI
          proposal.
        </p>
      </header>

      <div className="pipeline-notice" role="note">
        <Info size={17} aria-hidden="true" />
        <p>
          <strong>Proposal preview.</strong> Select a scenario and a stage to
          inspect the design. This view does not run agents, calculate scores or
          verify claims.
        </p>
      </div>

      <section
        className="pipeline-scenario"
        aria-labelledby={`${instanceId}-scenario-heading`}
      >
        <div className="pipeline-scenario-top">
          <h2 id={`${instanceId}-scenario-heading`}>Question scenario</h2>
          <div
            className="pipeline-scenario-options"
            aria-label="Question scenario"
          >
            {(Object.keys(scenarios) as ScenarioId[]).map((id) => (
              <button
                key={id}
                type="button"
                aria-pressed={scenarioId === id}
                onClick={() => setScenarioId(id)}
              >
                {scenarios[id].label}
              </button>
            ))}
          </div>
        </div>
        <p className="pipeline-question">“{scenario.question}”</p>
        <dl className="pipeline-query-context">
          <div>
            <dt>Illustrative intent</dt>
            <dd>{scenario.intent}</dd>
          </div>
          <div>
            <dt>Concept</dt>
            <dd>{scenario.concept}</dd>
          </div>
          <div>
            <dt>Proposed route</dt>
            <dd>{scenario.route}</dd>
          </div>
        </dl>
      </section>

      <div
        className="pipeline-stages"
        role="tablist"
        aria-label="Proposed pipeline stages"
      >
        {stages.map((item, index) => (
          <button
            key={item.id}
            id={`${instanceId}-stage-${index}`}
            type="button"
            role="tab"
            aria-selected={stageIndex === index}
            aria-controls={`${instanceId}-stage-panel`}
            tabIndex={stageIndex === index ? 0 : -1}
            onClick={() => selectStage(index)}
            onKeyDown={(event) => onStageKeyDown(event, index)}
          >
            <span className="pipeline-stage-number" aria-hidden="true">
              {index + 1}
            </span>
            <span>{item.label}</span>
            {index < stages.length - 1 && (
              <ArrowRight
                className="pipeline-stage-arrow"
                size={14}
                aria-hidden="true"
              />
            )}
          </button>
        ))}
      </div>

      <section
        className="pipeline-stage-panel"
        id={`${instanceId}-stage-panel`}
        role="tabpanel"
        aria-labelledby={`${instanceId}-stage-${stageIndex}`}
        tabIndex={0}
      >
        <div className="pipeline-stage-main">
          <div className="pipeline-detail-heading">
            <h2>{stage.title}</h2>
            <span>
              {stageIndex + 1} of {stages.length}
            </span>
          </div>
          <p className="pipeline-stage-description">{stage.description}</p>
          <h3>Proposed behavior</h3>
          <ul className="pipeline-behavior-list">
            {stage.proposed.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <p className="pipeline-reference">{stage.reference}</p>
        </div>
        <aside className="pipeline-current">
          <h3>Current local service</h3>
          <p>{stage.available}</p>
          <div className="pipeline-current-state">
            <span>Preview execution</span>
            <strong>Not run</strong>
          </div>
          {stage.id === "routing" && (
            <p className="pipeline-context-note">
              For this scenario, the proposed route is{" "}
              <strong>{scenario.route}</strong>. This selection is illustrative.
            </p>
          )}
          {stage.id === "verification" && (
            <div className="pipeline-uncomputed">
              <span>Claim support</span>
              <strong>Not evaluated</strong>
              <span>Citation coverage</span>
              <strong>Not computed</strong>
            </div>
          )}
        </aside>
      </section>

      {stage.id === "aggregation" && (
        <section
          className="pipeline-trust"
          aria-labelledby={`${instanceId}-trust-heading`}
        >
          <div className="pipeline-trust-heading">
            <div>
              <h2 id={`${instanceId}-trust-heading`}>
                Proposed TrustScore factors
              </h2>
              <p>
                No score is computed in this preview. An uncalibrated evidence
                index is not a probability of medical correctness.
              </p>
            </div>
            <span className="pipeline-trust-state">Not computed</span>
          </div>
          <dl className="pipeline-factors">
            {factors.map(([name, description]) => (
              <div key={name}>
                <dt>
                  {name}
                  <span>{description}</span>
                </dt>
                <dd>Not computed</dd>
              </div>
            ))}
          </dl>
          <details className="pipeline-formula">
            <summary>
              View the proposed scoring method{" "}
              <ChevronDown size={16} aria-hidden="true" />
            </summary>
            <div>
              <p>Presentation slide 6 proposes a per-claim index:</p>
              <code>
                z = clip(0.20R + 0.20Q + 0.15A + 0.10T + 0.10L + 0.15C + 0.10E −
                0.20F, 0, 1)
              </code>
              <p>
                R: reputation; Q: quality; A: agreement; T: recency; L:
                relevance; C: citation coverage; E: rule evidence; F: conflict.
              </p>
              <p>
                The proposal then calibrates the index against reviewed support
                labels. These weights are proposed specifications, not validated
                results. Final citation coverage requires claim verification.
              </p>
            </div>
          </details>
        </section>
      )}

      <section
        className="pipeline-evidence-boundary"
        aria-labelledby={`${instanceId}-evidence-heading`}
      >
        <div>
          <h2 id={`${instanceId}-evidence-heading`}>Two evidence channels</h2>
          <p>
            The proposal keeps source authority visible throughout retrieval and
            generation.
          </p>
        </div>
        <div className="pipeline-evidence-channel">
          <h3>Authoritative sources</h3>
          <p>
            Clinical guidance and drug information, with traceable source
            passages.
          </p>
          <span>Available in the current corpus</span>
        </div>
        <div className="pipeline-evidence-channel">
          <h3>Patient experiences</h3>
          <p>
            A separate anecdotal channel. Patient reports do not increase
            clinical claim scores.
          </p>
          <span>Planned; No data shown</span>
        </div>
      </section>

      <div className="pipeline-navigation">
        <button
          type="button"
          className="button secondary"
          onClick={() => selectStage(stageIndex - 1)}
          disabled={stageIndex === 0}
        >
          <ArrowLeft size={15} aria-hidden="true" /> Previous stage
        </button>
        <button
          type="button"
          className="button secondary"
          onClick={() => selectStage(stageIndex + 1)}
          disabled={stageIndex === stages.length - 1}
        >
          Next stage <ArrowRight size={15} aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}

export default PipelinePreview;
