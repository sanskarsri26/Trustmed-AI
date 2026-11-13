# Frontend UX brief

## Product goal

TrustMedAI helps people understand medical information and inspect the evidence
behind an answer. Diabetes is the initial domain. The interface should make the
answer readable, keep its source passages close, and explain uncertainty without
turning retrieval relevance into a claim of medical correctness.

The initial audience is people exploring general medical information. A secondary
research view supports classroom demonstrations of the proposed architecture.

## Core requirements

| Requirement | Interface decision | Project reference |
| --- | --- | --- |
| Traceable answers | Inline citations open the exact passage and original source. | Proposal Figures 1 and 5; presentation slides 2-4 |
| Visible evidence limits | Distinguish retrieved evidence, verified support and unavailable information. | Presentation slide 6; speaker script pages 1 and 4 |
| Separate evidence channels | Keep medical sources and future anecdotal patient experiences separate. | Proposal section II; presentation slide 3 |
| Inspectable provenance | Show titles, domains, sections, passage IDs and available metadata. Missing dates and hashes remain unknown. | Presentation slide 3 |
| Conversational context | Keep follow-ups in the current tab and provide a new-conversation action. | Proposal Figure 5 |
| Explainable architecture | Provide a separate interactive preview of Drug, Clinical and Lab scenarios and the proposed pipeline. | Presentation slide 4; speaker script page 3 |
| Honest TrustScore presentation | Show proposed factors without inventing a computed score or medical-correctness probability. | Presentation slide 6 and notes; speaker script page 4 |
| Responsive access | Support desktop reading, mobile evidence switching and keyboard navigation. | Frontend interaction requirements |

## Primary workflow

1. Open a sample conversation or start a new question.
2. Read the answer, with its origin and limitations visible.
3. Select a citation to inspect its exact source passage.
4. Compare the answer with the original source and available provenance.
5. Ask a follow-up or export the conversation with its citations.

In local mode, the interface shows evidence retrieval, model waiting and answer
streaming as separate states. It does not mark proposed verification or scoring
stages complete without an actual result.

## Screens

Two separate page entries support different reading needs. The original research
workspace remains at `/`; the additional end-user chat is at `/consumer.html`.
They share data contracts and API access, while keeping styles and conversation
state independent.

**End-user chat:** A short welcome and three clickable sample questions lead into
one conversation column. User questions appear as compact bubbles; answers read
as ordinary paragraphs. Citation hyperlinks beside statements open that answer's
matching source passage below the answer. A compact source list expands into exact
text and an original-source link. The composer stays visible as the conversation
scrolls. Detailed pipeline controls remain in the research workspace.

Each end-user response also has a compact semicircular TrustScore meter on a 0-10
display scale. An explicit backend score drives the needle; missing, pending and
not-applicable scores remain distinct from a real zero. Sample values are labeled
illustrative rather than presented as evaluated answer quality. This meter is an
evidence-strength display, not a patient-risk gauge or medical-correctness probability.

Only citation markers present in the answer and matched to returned evidence
become links. The interface does not invent statement-to-source mappings, add
links to uncited claims or treat linked claims as independently verified.

**Ask:** A conversation reading area and source reader share the main workspace.
The composer remains available below the conversation. Sources, research details
and patient experiences have separate views. On phones, conversation and evidence
are shown one region at a time.

**Sources:** Search the titles and text of available passages. Filter by evidence
channel and inspect the selected source. Sample mode contains three curated
MedlinePlus examples; local mode uses the current conversation's returned evidence.

**Pipeline preview:** Select a Drug, Clinical or Lab scenario, then inspect query
routing, hybrid retrieval, evidence aggregation and TrustScore, generation, and
claim verification. Every preview stage distinguishes proposed behavior from the
current local service. Proposed scoring factors remain not computed.

**About:** Explain the research purpose, implementation boundaries and session
behavior in plain language.

## Implementation boundaries

Sample mode is independent of the model and corpus setup. Its answers are curated
interface examples, not captured inference or evaluation results. Unsupported
sample questions receive an explicit unavailable response.

Local mode connects to the existing loopback chat service through a same-origin
proxy. It accepts actual evidence and streaming content, preserves errors and
interrupted states, and never silently substitutes a sample response. Routing and
graph retrieval exist in separate project workflows. Specialist execution,
TrustScore and independent claim verification are not implemented in this chat API.

Patient-experience data is not connected. No patient stories, clinical-confidence
numbers, source dates, content hashes or completed-agent traces are invented.
Conversations live in browser memory and clear on reload. Local mode sends the
conversation context to the local backend; there are no patient records or accounts.

The TrustScore design measures evidence support. The speaker script's loose
reference to "actual accuracy" should not replace the detailed claim-support
calibration definition in slide 6. The eight-second p95 target is a planned
experiment target, not a frontend service guarantee.

## Design and acceptance

Use a restrained green frame, a white reading surface and one text family. The
answer-to-passage connection is the main visual feature. Keep architecture details
secondary to the medical information, preserve readable source text and use explicit
empty, loading, error and full states.

Acceptance covers citation selection, follow-ups, source filtering, empty states,
Markdown export, pipeline scenarios, keyboard controls, mobile navigation, stream
completion, service failures and cancellation. Live medical inference requires the
separate model/corpus setup and is not established by interface or fixture tests.

The final product audience and shared hosting remain open decisions. The current
prototype can be reviewed locally without deploying the unauthenticated API.

## Reference materials

- FinalProposal573-3 (1).pdf: six-page research proposal.
- Group1-ProjectTrustMedAI-FA26-Group-Project-Presentation (1).pptx: eleven slides and speaker notes.
- Presentation-10_24.pdf: eight-page speaker script for that presentation.

The speaker script reinforces the existing requirements and contains no UI mockup.
The current source code governs capability labels where older project documents
reflect earlier milestones.
