# Comprehensive evaluation work plan

The evaluation extension measures the requested retrieval, routing, grounding,
citation, TrustScore, relevance, abstention, memory, anecdote separation, source
balance, efficiency, degradation, and end-to-end dimensions. Work is divided
into focused, verified commits so each metric and regression can be reviewed.
No empty commits or rewritten pre-existing history are needed.

Keep three kinds of evidence distinct: deterministic engineering checks,
internal development annotations, and independent held-out review. Missing
judgments must remain unscored. A model verifier is not an independent reviewer.
Historical handoff captures can reproduce retrieval results but do not establish
current service availability or new end-to-end performance.

Runtime configuration and input hashes must accompany results. Evaluation-only
fields must never reach a model adapter. Exclude secrets, patient conversations,
and raw generated medical responses from committed reports. Preserve the
13-document and 59-document snapshots and the frozen calibration separately.
