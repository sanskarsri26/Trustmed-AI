# TrustScore latency

The grounded answer pipeline computes TrustScore locally after model-assisted claim verification. Before this change, each cited-passage check waited for the previous model request. Graph evidence can require a second supporting-sentence judgment, and one repair pass can repeat unchanged checks. These remote calls can dominate the time before a score is returned.

Voyager now defaults to two concurrent model checks per answer. Set `TRUSTMED_VOYAGER_VERIFICATION_WORKERS=1` to restore sequential execution; values from 1 through 4 are accepted. Custom verifier callbacks and the Sol provider remain sequential unless explicitly opted in through `finalize(..., verification_workers=N)`. The limit applies per answer, so simultaneous users can multiply upstream concurrency. The existing retry and timeout behavior still applies to each request. Cancelling queued checks does not interrupt an HTTP request already in progress.

Canonical PostgreSQL checks remain on the calling thread. Model calls inherit the answer's context and append to a locked per-answer audit. Claims, contradictions, graph supporting sentences, and publication guards retain their existing checks and ordering. Exact claim/evidence judgments and complete passage provenance checks are reused only within one finalization, including repair. Transport failures and database exceptions are not retained across repair.

Use `verification_metadata.phase_seconds` to identify the delay:

| Phase | Includes |
| --- | --- |
| `generation` | Initial draft and any repair generation |
| `verification` | Canonical checks, deterministic guards, and model support judgments |
| `scoring` | Local TrustScore factor and calibration calculations |
| `patient_experience` | Optional anecdote summary and verification |

These phases exclude retrieval. Parallel model request durations in `model_metadata.requests` overlap, so adding them does not give wall time. Callback counts and cache sizes in `verification_metadata` help identify repeated work.

`CALIBRATION_PENDING` has a separate meaning: the reviewed calibration artifact was not supplied. In that state, `score_0_100` remains null regardless of how quickly verification finishes. A numeric score requires a reviewed development-label calibration file passed to the existing `--calibration` option; a waiting UI cannot create it.

## Validation scope

Tests cover overlapping bounded calls, ordered equivalent results, contradiction precedence, graph checks, caller-thread provenance, exact cache invalidation, failure recovery, and audit isolation between simultaneous answers. Transport fixtures do not contact Voyager or establish medical accuracy.

A controlled simulation with eight independent 40 ms verifier calls took approximately 0.323 s sequentially and 0.162 s with two workers, returning identical verification results. Repeating the exact checks with the same per-answer cache made no additional model calls. This illustrates removed serialization; live Voyager latency, queuing, and rate limits still require measurement with the deployed integration.

The published HTTP chat endpoint remains the baseline S-citation stream without a TrustScore field. The grounded pipeline returns E/P citations and a structured score through its separate CLI path. An unpublished chat integration must call this shared finalization path to receive these changes. The screenshot integration's streaming behavior cannot be established from that baseline endpoint alone.
