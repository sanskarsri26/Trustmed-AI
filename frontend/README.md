# TrustMedAI frontend

A local, responsive research prototype with conversation, exact-passage inspection,
a source library, and an interactive preview of the proposed architecture.

[View the prototype screenshot](../docs/frontend-preview.png).

## Start the prototype

Node.js 22.12+ is required. From the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the printed local URL, normally `http://127.0.0.1:5173`.

Sample mode is the default. It needs no API key, Python environment, model,
database, or corpus download. Three curated examples illustrate the Lab, Drug,
and Clinical topics. These are UI fixtures, not measured model outputs.
Custom questions in sample mode produce an explicit unavailable state.

## Connect the existing local API

Start Ollama and `scripts/serve_local_chat.py` as described in the repository
README. This requires the local corpus/chunks, embedding model, and generation
model; those artifacts are not included with this frontend. Then choose
**Local backend** in the top bar.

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
- Follow-ups submit conversation context within the backend's limits.
- Conversations live in memory for the current tab; reload clears them.
- Markdown export includes questions, answers, states, and cited passages.
- Source search, evidence filters, navigation, and evidence tabs use URL parameters.
- Pipeline preview illustrates all five proposed stages and the Drug/Clinical/Lab
  scenarios. TrustScore factors remain **Not computed**; no agents are executed.
- The patient-experience channel stays separate and explicitly unavailable.
- Keyboard navigation, mobile panel switching, focus states, and reduced motion
  are supported. Source content is rendered as text; unsafe source URLs are rejected.

Sample passages were checked against these source pages on November 11, 2026:
[A1C test](https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/),
[metformin](https://medlineplus.gov/druginfo/meds/a696005.html), and
[type 2 diabetes](https://medlineplus.gov/diabetestype2.html).
Fixture IDs start with `sample-` and are separate from runtime corpus IDs.
Publication dates, content hashes, and scores are not invented when absent.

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
