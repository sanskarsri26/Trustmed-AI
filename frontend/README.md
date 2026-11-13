# TrustMedAI frontend

A pair of local, responsive prototypes sharing the same API and evidence contracts.

- **Research workspace:** `/` retains conversation, exact-passage inspection,
  a source library and the proposed architecture preview.
- **End-user chat:** `/consumer.html` offers a single conversation column,
  clickable starter questions, inline citation hyperlinks and expandable source passages.

[Research workspace screenshot](../docs/frontend-preview.png) ·
[End-user chat screenshot](../docs/frontend-consumer-preview.png) ·
[Mobile meter screenshot](../docs/frontend-consumer-mobile.png).

## Start the prototype

Node.js 22.12+ is required. From the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the printed local URL, normally `http://127.0.0.1:5173`.
Open `http://127.0.0.1:5173/consumer.html` for the additional end-user prototype.
Both pages are included in the production build; the research entry point is unchanged.

Sample mode is the default. It needs no API key, Python environment, model,
database, or corpus download. Three curated examples illustrate the Lab, Drug,
and Clinical topics. These are UI fixtures, not measured model outputs.
Custom questions in sample mode produce an explicit unavailable state.

## Connect the existing local API

Start Ollama and `scripts/serve_local_chat.py` as described in the repository
README. This requires the local corpus/chunks, embedding model, and generation
model; those artifacts are not included with this frontend. Then choose
**Local backend** in the response-mode selector. It is in the top bar of the
research workspace and above the composer in the end-user chat.

The frontend expects the existing API at `http://127.0.0.1:8765`:

| Browser request | Python route |
| --- | --- |
| `GET /api/health` | `GET /health` |
| `POST /api/chat` | `POST /chat` |

Vite's local proxy forwards requests and sets the backend's same-origin header.
It preserves the API's loopback binding and cross-origin restrictions. Both
development and production-preview commands include this proxy. A plain static
file host needs an equivalent server-side proxy before local mode can work.
Keep the local API and this unauthenticated prototype on loopback.

The adapter consumes NDJSON evidence, token, done, and error events. Evidence
appears before generation; queued requests stay visibly pending. An interrupted
or malformed stream is an error. It never silently substitutes a sample answer.
Stop cancels the browser request; it does not cancel the model's server work.
The UI shows an incomplete-answer notice when the model reaches its output limit.

## Included behavior

- Inline citation controls open the returned passage and its original source.
- End-user citations are native hyperlinks to source sections unique to each answer.
  Expanding one shows its exact passage and safe original-source URL. Unmatched
  citations stay visibly unavailable; uncited statements are not automatically linked.
- Follow-ups submit conversation context within the backend's limits.
- Conversations live in memory for the current tab; reload clears them.
- Markdown export includes questions, answers, states, and cited passages.
- Source search, evidence filters, navigation, and evidence tabs use URL parameters.
- Pipeline preview illustrates all five proposed stages and the Drug/Clinical/Lab
  scenarios. TrustScore factors remain **Not computed**; no agents are executed.
- The patient-experience channel stays separate and explicitly unavailable.
- Keyboard navigation, mobile panel switching, focus states, and reduced motion
  are supported. Source content is rendered as text; unsafe source URLs are rejected.
- The end-user composer stays visible while the conversation scrolls. New chat can
  be undone, and separate page entries keep its styles and session independent.

Sample passages were checked against these source pages on November 11, 2026:
[A1C test](https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/),
[metformin](https://medlineplus.gov/druginfo/meds/a696005.html), and
[type 2 diabetes](https://medlineplus.gov/diabetestype2.html).
Fixture IDs start with `sample-` and are separate from runtime corpus IDs.
Publication dates and content hashes remain unknown when absent.
The end-user introduction to type 2 diabetes uses the same MedlinePlus page,
checked on November 12, 2026.

## End-user TrustScore meter

Each response includes a semicircular 0-10 meter. Sample conversations with sources
use a clearly labeled **7.5 / 10 illustrative sample value** to demonstrate the UI;
this is not a score calculated from their answers.

Live scores come only from an optional `trust_score` field in the final `done`
event. The frontend accepts a numeric value from 0 through 10, or the grounded
pipeline's explicit object with `status: "CALIBRATED"` and `score_0_100` from 0
through 100. That defined 0-100 value is divided by ten for display.

`CALIBRATION_PENDING` shows **Awaiting calibration**; `NO_FACTUAL_CLAIMS` shows
**Not applicable**. Missing, malformed or out-of-range values show **Not provided**
with no needle. A real zero remains **0.0 / 10**. Scores are never inferred from
citation counts or source names.

The existing loopback chat endpoint currently supplies no TrustScore. The separate
grounded pipeline has a scoring engine, but needs an HTTP/event bridge before its
score can reach this page. TrustScore represents evidence strength, not patient
risk or the probability that medical information is correct.

## Verify and build

```powershell
npm test
npm run build
npm run preview -- --port 4173
```

Preview serves the built frontend at `http://127.0.0.1:4173`.

The current chat API generates answers but does not perform the proposal's
specialist execution, claim verification, or TrustScore calculation. Separate
routing and knowledge-graph workflows exist elsewhere in the project. This UI
does not promote retrieval or citation presence into a medical-correctness score.

The requirements and capability review are in
[the UX brief](../docs/frontend-ux-brief.md) and
[integration details](../docs/frontend-integration.md).
