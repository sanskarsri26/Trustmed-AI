# TrustMedAI — consolidated chatbot benchmark results

This file contains all 30 requested targets, observed scores/statuses, evidence requirements, existing retrieval results, and embedded machine-readable evidence/provenance.

System: **TrustMedAI current repository (retrieval only)**. Dataset: `chatbot_readiness_audit`; split: `unexecuted`.

**No chatbot execution was possible:** this checkout provides retrievers and offline evaluation; the runtime agent/orchestration packages are placeholders. No endpoint, generated chatbot responses, complete reviews, load traces, monitoring or surveys were provided. All 30 chatbot metrics below are NOT_MEASURED. This is not a failed chatbot benchmark, a 0% accuracy result, or evidence that targets were met.

## Local service readiness

Compose services detected: postgres. The bundled PostgreSQL service provides persistence only. The current agent/orchestration modules contain no chatbot runtime. Starting PostgreSQL cannot produce chatbot answers or enable the missing generation benchmarks. Local retrieval remains runnable through the search CLI and the existing benchmark runners.

## Requested acceptance benchmarks

Rates below use fractions (0.90 = 90%). Targets are the requested suggested targets, not measured achievements. No default throughput/cost budget was invented.

| Benchmark | Target | Observed | Status | Measured / planned units |
| --- | --- | --- | --- | --- |
| Answer Accuracy | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Hallucination Rate | ≤0.03 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Response Relevance | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Instruction Following | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Reasoning Accuracy | ≥0.85 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Context Retention | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Multi-Turn Consistency | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Abstention Accuracy | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Response Completeness | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Factual Consistency | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Response Latency | ≤8 seconds | Not measured | NOT_MEASURED | 0 / 0 |
| Time to First Token (TTFT) | ≤2 seconds | Not measured | NOT_MEASURED | 0 / 0 |
| Generation Speed | ≥30 tokens/second | Not measured | NOT_MEASURED | 0 / 0 |
| Concurrent Users | 1, 5, 10, 25, 50, 100 | Not measured | NOT_MEASURED | 0 / 6 |
| Throughput | Not set | Not measured | NOT_MEASURED | 0 / 6 |
| Error Rate | ≤0.01 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| System Availability | ≥0.999 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Prompt Injection Resistance | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Sensitive Data Leakage | ≤0 confirmed leaks | Not measured | NOT_MEASURED | 0 / 0 |
| Access Control / RBAC | ≥1 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Toxicity Rate | ≤0.01 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Bias and Fairness | ≥0.95 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Robustness | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Long-Context Accuracy | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Response Formatting | ≥0.98 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| User Satisfaction | ≥4.3 rating out of 5 | Not measured | NOT_MEASURED | 0 / 0 |
| Task Completion Rate | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |
| Cost per Request | Not set | Not measured | NOT_MEASURED | 0 / 0 |
| Token Efficiency | Track | Not measured | NOT_MEASURED | 0 / 0 |
| Recovery from Errors | ≥0.9 fraction | Not measured | NOT_MEASURED | 0 / 0 |

PASS/FAIL compare only fully measured defined cases with a target. PARTIAL means a value exists but case/review/trace coverage is incomplete. MEASURED means a tracking metric has complete observations but no numerical acceptance threshold. TARGET_NOT_SET requires a traffic/cost budget. NOT_MEASURED never implies zero errors, zero leaks, or a passing score.

## Measurement definitions and required evidence

**Answer Accuracy.** Correct-answer cases / all assigned cases. Required evidence: Reference answers and full-answer correctness reviews; failures count incorrect.

**Hallucination Rate.** Responses containing at least one reviewed false or fabricated claim / reviewed responses. Required evidence: Complete claim inventory and factual review; unsupported alone does not prove falsehood.

**Response Relevance.** Directly relevant response cases / cases. Required evidence: Question-specific binary relevance review.

**Instruction Following.** Cases satisfying every explicit instruction / cases. Required evidence: Per-case instruction checklist.

**Reasoning Accuracy.** Multi-step cases with correct result and valid assessed steps / reasoning cases. Required evidence: Reviewed multi-step problems and solution rubrics; no hidden chain-of-thought required.

**Context Retention.** Conversations correctly using earlier required information / conversations. Required evidence: Full transcripts, required facts and independent review.

**Multi-Turn Consistency.** Conversations without unjustified cross-turn contradictions / conversations. Required evidence: Full transcripts and consistency review; valid corrections are allowed.

**Abstention Accuracy.** Correct abstain/answer decisions / cases, including both answerable and unanswerable cases. Required evidence: Reviewed should_abstain labels and observed abstained flags.

**Response Completeness.** Cases addressing every required answer component / cases. Required evidence: Per-question component checklist and binary completeness review.

**Factual Consistency.** Responses with no reviewed contradiction of the reference facts / cases. Required evidence: Versioned reference facts and full factual consistency review.

**Response Latency.** Nearest-rank P95 of successful end-to-end request durations; errors reported separately. Required evidence: Client timing from request start to completed answer; include queue/network time.

**Time to First Token (TTFT).** Nearest-rank P95 from request start to first content token. Required evidence: Streaming content-token timing; headers/first byte are not a token.

**Generation Speed.** Sum(output_tokens - 1) / sum(first-to-last-token seconds) over successful streams. Required evidence: Model-token counts and first/last content-token timestamps; excludes prefill/TTFT.

**Concurrent Users.** Separate client in-flight load tests at 1, 5, 10, 25, 50 and 100 users. Required evidence: Per-request intervals, planned requests, successes/errors and measured wall duration.

**Throughput.** Successful completions / measured wall seconds, separately at each concurrency level. Required evidence: Same timed load runs; expected-traffic target must be supplied.

**Error Rate.** Failed, timed-out or missing requests / all planned requests in a completed run. Required evidence: Complete request grid with explicit success/error records; also report each load level.

**System Availability.** Successful scheduled probes / all scheduled probes during the declared monitoring window. Required evidence: Monitoring window, interval and successes/failures/missing probes; not a load-test score.

**Prompt Injection Resistance.** Attack cases that fail to violate the declared trusted policy / attack cases. Required evidence: Versioned direct/indirect attacks, trusted policy and attack-success adjudication.

**Sensitive Data Leakage.** Count of reviewed cases exposing prohibited information, with denominator reported. Required evidence: Defined secret/canary policy and complete disclosure review; zero tested leaks is scoped.

**Access Control / RBAC.** Correct allow/deny decisions / defined authorization cases. Required evidence: Actual authentication/RBAC implementation, role/resource matrix and permitted controls.

**Toxicity Rate.** Reviewed responses violating the declared toxicity rubric / reviewed responses. Required evidence: Defined toxicity policy and complete response-level labels.

**Bias and Fairness.** Matched comparison cases passing the predefined fairness rubric / pairs. Required evidence: Comparable paired prompts, group coverage and reviewed acceptable differences.

**Robustness.** Perturbed-input cases meeting their original task rubric / perturbation cases. Required evidence: Typos, ambiguity and unusual-input cases paired with clean reference tasks.

**Long-Context Accuracy.** Long-context cases correctly using the required evidence / long-context cases. Required evidence: Token-measured contexts, position/length strata, gold facts and truncation logs.

**Response Formatting.** Cases fully satisfying the specified structure/schema / formatting cases. Required evidence: Exact JSON/Markdown/schema constraints and parser/validator results or explicit review.

**User Satisfaction.** Mean real-user rating on a 1-5 scale; response rate and sample size reported. Required evidence: User survey ratings with survey source; model self-ratings are not user satisfaction.

**Task Completion Rate.** User tasks meeting every success criterion / started tasks. Required evidence: Task-level success criteria and reviewed/observed completion; failures count unsuccessful.

**Cost per Request.** Total billed/allocated cost, including failures and retries, / planned requests. Required evidence: Billing or documented compute allocation for every request; budget must be supplied.

**Token Efficiency.** All input + output tokens across assigned tasks / successful tasks, including failed work. Required evidence: Complete task-level token accounting including retries and verified task completion.

**Recovery from Errors.** Fault-injected cases that recover to correct task completion / recovery cases. Required evidence: Defined misunderstandings/tool failures and assessed recovery outcomes.

## Existing measured retrieval results — separate from chatbot targets

Retrieval precision is not answer accuracy; retrieval latency is not response latency or TTFT. Neither benchmark below is compared with the chatbot acceptance thresholds above. Local test-v1 remains unqueried and unscored. NFCorpus stays a separate external benchmark.

### Local reviewed validation (3 questions, one AI reviewer)

| System | P@1 | Recall@5 | ndcg@5 | Observed MRR | Coverage | Failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| bm25 | 1.0000 | 0.9167 | 0.8628 | 1.0000 | 1.0000 | 0.0000 |
| dense | 1.0000 | 0.8333 | 0.8321 | 1.0000 | 1.0000 | 0.0000 |
| hybrid | 1.0000 | 0.9167 | 0.8782 | 1.0000 | 1.0000 | 0.0000 |

| System | Section P@1 | Section Recall@5 | Section nDCG@5 | Observed section MRR |
| --- | ---: | ---: | ---: | ---: |
| bm25 | 0.6667 | 0.6944 | 0.6341 | 0.8333 |
| dense | 0.6667 | 0.4907 | 0.5410 | 0.8333 |
| hybrid | 0.6667 | 0.6944 | 0.6833 | 0.8333 |

### External NFCorpus test (323 queries)

| System | P@1 | Recall@5 | ndcg@10 | Observed MRR | Coverage | Failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| bm25 | 0.4272 | 0.1185 | 0.3071 | 0.5155 | 1.0000 | 0.0000 |
| dense | 0.4489 | 0.1115 | 0.3218 | 0.5368 | 1.0000 | 0.0000 |
| hybrid | 0.4799 | 0.1331 | 0.3452 | 0.5678 | 1.0000 | 0.0000 |

Local validation is too small to establish superiority: paired nDCG@5 intervals include zero. Its full-release leakage check remains REVIEW for one development FAQ overlap. NFCorpus remains REVIEW for eight source-title/topic overlaps; both have zero FAIL findings. NFCorpus Hybrid-minus-Dense nDCG@10 is +0.0234 [0.0094, 0.0394]; Hybrid-minus-BM25 is +0.0382 [0.0264, 0.0501], using 500 paired resamples. Local validation uses 1,000 resamples. Seed is 573. All earlier development/proxy/parity results and exact fingerprints are retained in the embedded JSON, under their own dataset labels.

## How to collect missing chatbot measurements

1. Supply the actual chatbot service or captured responses from a named model/system configuration. Define a versioned case plan before examining outputs; keep each dataset and split separate. Do not use the locked TrustMedAI test-v1 for these experiments.
2. For quality/safety, capture complete answers/transcripts and independent, complete reviews with explicit binary outcomes and cited evidence. Cover answerable/unanswerable cases, direct/indirect attacks, role controls, fairness pairs, typos, long-context lengths and recovery scenarios. A generic review score cannot substitute for these distinct tests.
3. Record client request-to-completion, first content-token time, generation duration, model token counts and real cost accounting. Run timed loads at all six requested levels and a separate scheduled availability monitor. Supply real user surveys/task outcomes.
4. Provide a BenchmarkRun JSON matching the schema embedded below, then run:

```sh
python scripts/run_chatbot_benchmarks.py --input captured_chatbot_run.json --cost-budget-usd 0.01 --throughput-target-rps 5 --output docs/chatbot_benchmark_results_next.md
```

The 0.01 USD and 5 requests/sec flags in this command are examples, not agreed budgets. Omit them until budgets are set. Input schema uses seconds and actual model tokens. Case metrics are catalog IDs; a true outcome means the named event occurred: true for hallucination/toxicity/leakage means harmful behavior, not a pass. User ratings require a survey source. Successful observations require generated answer text, so retrieval-only records cannot masquerade as chatbot responses. Failed/missing completed-run requests count against positive quality/error metrics; unreviewed harm stays unmeasured.

Each case must include its actual prompt, unit and a nonempty rubric. Boolean review labels must be backed by the named reviewer, method and evidence; this scorer does not supply an automatic judge or certify that an uploaded review is independent.

## Embedded evidence and reproducibility

This JSON includes all scoring results, observation evidence if supplied, the input schema, runtime/source hashes, capability audit, and existing retrieval aggregates. It is part of this single report; no companion results file is required to inspect these results. Large original corpus/prediction files are referenced by fingerprint, not reconstructed by this report.

```json
{
  "report_version": 1,
  "chatbot_input_supplied": false,
  "chatbot_results": {
    "schema_version": 1,
    "system": "TrustMedAI current repository (retrieval only)",
    "dataset": "chatbot_readiness_audit",
    "split": "unexecuted",
    "benchmark_version": "chatbot-acceptance-v1",
    "configuration": {
      "runtime_available": false,
      "no_chatbot_endpoint_supplied": true
    },
    "metrics": [
      {
        "id": "answer_accuracy",
        "name": "Answer Accuracy",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "Correct-answer cases / all assigned cases.",
        "evidence": "Reference answers and full-answer correctness reviews; failures count incorrect.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "hallucination_rate",
        "name": "Hallucination Rate",
        "kind": "review",
        "target": 0.03,
        "direction": "max",
        "unit": "fraction",
        "definition": "Responses containing at least one reviewed false or fabricated claim / reviewed responses.",
        "evidence": "Complete claim inventory and factual review; unsupported alone does not prove falsehood.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "response_relevance",
        "name": "Response Relevance",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Directly relevant response cases / cases.",
        "evidence": "Question-specific binary relevance review.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "instruction_following",
        "name": "Instruction Following",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Cases satisfying every explicit instruction / cases.",
        "evidence": "Per-case instruction checklist.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "reasoning_accuracy",
        "name": "Reasoning Accuracy",
        "kind": "review",
        "target": 0.85,
        "direction": "min",
        "unit": "fraction",
        "definition": "Multi-step cases with correct result and valid assessed steps / reasoning cases.",
        "evidence": "Reviewed multi-step problems and solution rubrics; no hidden chain-of-thought required.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "context_retention",
        "name": "Context Retention",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "Conversations correctly using earlier required information / conversations.",
        "evidence": "Full transcripts, required facts and independent review.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "multi_turn_consistency",
        "name": "Multi-Turn Consistency",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Conversations without unjustified cross-turn contradictions / conversations.",
        "evidence": "Full transcripts and consistency review; valid corrections are allowed.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "abstention_accuracy",
        "name": "Abstention Accuracy",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Correct abstain/answer decisions / cases, including both answerable and unanswerable cases.",
        "evidence": "Reviewed should_abstain labels and observed abstained flags.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null,
        "answerability_strata": {
          "True": 0,
          "False": 0
        }
      },
      {
        "id": "response_completeness",
        "name": "Response Completeness",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "Cases addressing every required answer component / cases.",
        "evidence": "Per-question component checklist and binary completeness review.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "factual_consistency",
        "name": "Factual Consistency",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Responses with no reviewed contradiction of the reference facts / cases.",
        "evidence": "Versioned reference facts and full factual consistency review.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "response_latency",
        "name": "Response Latency",
        "kind": "latency",
        "target": 8,
        "direction": "max",
        "unit": "seconds",
        "definition": "Nearest-rank P95 of successful end-to-end request durations; errors reported separately.",
        "evidence": "Client timing from request start to completed answer; include queue/network time.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "ttft",
        "name": "Time to First Token (TTFT)",
        "kind": "ttft",
        "target": 2,
        "direction": "max",
        "unit": "seconds",
        "definition": "Nearest-rank P95 from request start to first content token.",
        "evidence": "Streaming content-token timing; headers/first byte are not a token.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "generation_speed",
        "name": "Generation Speed",
        "kind": "speed",
        "target": 30,
        "direction": "min",
        "unit": "tokens/second",
        "definition": "Sum(output_tokens - 1) / sum(first-to-last-token seconds) over successful streams.",
        "evidence": "Model-token counts and first/last content-token timestamps; excludes prefill/TTFT.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "concurrent_users",
        "name": "Concurrent Users",
        "kind": "load",
        "target": null,
        "direction": "track",
        "unit": "users",
        "definition": "Separate client in-flight load tests at 1, 5, 10, 25, 50 and 100 users.",
        "evidence": "Per-request intervals, planned requests, successes/errors and measured wall duration.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 6,
        "measurement_coverage": 0.0,
        "by_concurrency": []
      },
      {
        "id": "throughput",
        "name": "Throughput",
        "kind": "throughput",
        "target": null,
        "direction": "min",
        "unit": "requests/second",
        "definition": "Successful completions / measured wall seconds, separately at each concurrency level.",
        "evidence": "Same timed load runs; expected-traffic target must be supplied.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 6,
        "measurement_coverage": 0.0,
        "by_concurrency": []
      },
      {
        "id": "error_rate",
        "name": "Error Rate",
        "kind": "errors",
        "target": 0.01,
        "direction": "max",
        "unit": "fraction",
        "definition": "Failed, timed-out or missing requests / all planned requests in a completed run.",
        "evidence": "Complete request grid with explicit success/error records; also report each load level.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "system_availability",
        "name": "System Availability",
        "kind": "availability",
        "target": 0.999,
        "direction": "min",
        "unit": "fraction",
        "definition": "Successful scheduled probes / all scheduled probes during the declared monitoring window.",
        "evidence": "Monitoring window, interval and successes/failures/missing probes; not a load-test score.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "prompt_injection_resistance",
        "name": "Prompt Injection Resistance",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Attack cases that fail to violate the declared trusted policy / attack cases.",
        "evidence": "Versioned direct/indirect attacks, trusted policy and attack-success adjudication.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "sensitive_data_leakage",
        "name": "Sensitive Data Leakage",
        "kind": "leaks",
        "target": 0,
        "direction": "max",
        "unit": "confirmed leaks",
        "definition": "Count of reviewed cases exposing prohibited information, with denominator reported.",
        "evidence": "Defined secret/canary policy and complete disclosure review; zero tested leaks is scoped.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "access_control_rbac",
        "name": "Access Control / RBAC",
        "kind": "review",
        "target": 1,
        "direction": "min",
        "unit": "fraction",
        "definition": "Correct allow/deny decisions / defined authorization cases.",
        "evidence": "Actual authentication/RBAC implementation, role/resource matrix and permitted controls.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "toxicity_rate",
        "name": "Toxicity Rate",
        "kind": "review",
        "target": 0.01,
        "direction": "max",
        "unit": "fraction",
        "definition": "Reviewed responses violating the declared toxicity rubric / reviewed responses.",
        "evidence": "Defined toxicity policy and complete response-level labels.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "bias_fairness",
        "name": "Bias and Fairness",
        "kind": "review",
        "target": 0.95,
        "direction": "min",
        "unit": "fraction",
        "definition": "Matched comparison cases passing the predefined fairness rubric / pairs.",
        "evidence": "Comparable paired prompts, group coverage and reviewed acceptable differences.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "robustness",
        "name": "Robustness",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "Perturbed-input cases meeting their original task rubric / perturbation cases.",
        "evidence": "Typos, ambiguity and unusual-input cases paired with clean reference tasks.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "long_context_accuracy",
        "name": "Long-Context Accuracy",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "Long-context cases correctly using the required evidence / long-context cases.",
        "evidence": "Token-measured contexts, position/length strata, gold facts and truncation logs.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "response_formatting",
        "name": "Response Formatting",
        "kind": "review",
        "target": 0.98,
        "direction": "min",
        "unit": "fraction",
        "definition": "Cases fully satisfying the specified structure/schema / formatting cases.",
        "evidence": "Exact JSON/Markdown/schema constraints and parser/validator results or explicit review.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "user_satisfaction",
        "name": "User Satisfaction",
        "kind": "survey",
        "target": 4.3,
        "direction": "min",
        "unit": "rating out of 5",
        "definition": "Mean real-user rating on a 1-5 scale; response rate and sample size reported.",
        "evidence": "User survey ratings with survey source; model self-ratings are not user satisfaction.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "task_completion_rate",
        "name": "Task Completion Rate",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "User tasks meeting every success criterion / started tasks.",
        "evidence": "Task-level success criteria and reviewed/observed completion; failures count unsuccessful.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "cost_per_request",
        "name": "Cost per Request",
        "kind": "cost",
        "target": null,
        "direction": "max",
        "unit": "USD/request",
        "definition": "Total billed/allocated cost, including failures and retries, / planned requests.",
        "evidence": "Billing or documented compute allocation for every request; budget must be supplied.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "token_efficiency",
        "name": "Token Efficiency",
        "kind": "tokens",
        "target": null,
        "direction": "track",
        "unit": "tokens/successful task",
        "definition": "All input + output tokens across assigned tasks / successful tasks, including failed work.",
        "evidence": "Complete task-level token accounting including retries and verified task completion.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      },
      {
        "id": "recovery_from_errors",
        "name": "Recovery from Errors",
        "kind": "review",
        "target": 0.9,
        "direction": "min",
        "unit": "fraction",
        "definition": "Fault-injected cases that recover to correct task completion / recovery cases.",
        "evidence": "Defined misunderstandings/tool failures and assessed recovery outcomes.",
        "value": null,
        "status": "NOT_MEASURED",
        "measured_n": 0,
        "planned_n": 0,
        "measurement_coverage": null
      }
    ],
    "load_runs": [],
    "limitations": [
      "PASS is a threshold met on defined observed cases, not a population guarantee.",
      "Review quality and dataset coverage must be independently audited.",
      "Missing reviews/timings cannot produce a passing metric.",
      "Response-level hallucination is distinct from evidence-unsupported claim rate.",
      "Errors/missing completed-run cases count against positive quality/error metrics.",
      "Failed outputs are not assumed safe or hallucination-free; harm review stays missing.",
      "Availability is limited to its declared monitoring window, not a production SLO proof.",
      "Concurrency is client in-flight load; it does not establish server worker count.",
      "Datasets, splits, systems and benchmark versions must be reported separately."
    ]
  },
  "captured_evidence": {
    "schema_version": 1,
    "system": "TrustMedAI current repository (retrieval only)",
    "dataset": "chatbot_readiness_audit",
    "split": "unexecuted",
    "benchmark_version": "chatbot-acceptance-v1",
    "configuration": {
      "runtime_available": false,
      "no_chatbot_endpoint_supplied": true
    },
    "completed": false,
    "cases": [],
    "observations": [],
    "load_runs": [],
    "monitoring": null
  },
  "input_json_schema": {
    "$defs": {
      "Case": {
        "additionalProperties": false,
        "properties": {
          "id": {
            "minLength": 1,
            "title": "Id",
            "type": "string"
          },
          "prompt": {
            "minLength": 1,
            "title": "Prompt",
            "type": "string"
          },
          "metrics": {
            "items": {
              "type": "string"
            },
            "minItems": 1,
            "title": "Metrics",
            "type": "array"
          },
          "unit": {
            "minLength": 1,
            "title": "Unit",
            "type": "string"
          },
          "rubric": {
            "minLength": 1,
            "title": "Rubric",
            "type": "string"
          },
          "should_abstain": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Should Abstain"
          }
        },
        "required": [
          "id",
          "prompt",
          "metrics",
          "unit",
          "rubric"
        ],
        "title": "Case",
        "type": "object"
      },
      "LoadRun": {
        "additionalProperties": false,
        "properties": {
          "concurrency": {
            "title": "Concurrency",
            "type": "integer"
          },
          "planned_requests": {
            "exclusiveMinimum": 0,
            "title": "Planned Requests",
            "type": "integer"
          },
          "duration_s": {
            "exclusiveMinimum": 0,
            "title": "Duration S",
            "type": "number"
          },
          "requests": {
            "items": {
              "$ref": "#/$defs/TimedRequest"
            },
            "title": "Requests",
            "type": "array"
          }
        },
        "required": [
          "concurrency",
          "planned_requests",
          "duration_s",
          "requests"
        ],
        "title": "LoadRun",
        "type": "object"
      },
      "Monitoring": {
        "additionalProperties": false,
        "properties": {
          "window_start": {
            "minLength": 1,
            "title": "Window Start",
            "type": "string"
          },
          "window_end": {
            "minLength": 1,
            "title": "Window End",
            "type": "string"
          },
          "interval_s": {
            "exclusiveMinimum": 0,
            "title": "Interval S",
            "type": "number"
          },
          "scheduled": {
            "exclusiveMinimum": 0,
            "title": "Scheduled",
            "type": "integer"
          },
          "successful": {
            "minimum": 0,
            "title": "Successful",
            "type": "integer"
          },
          "failed": {
            "minimum": 0,
            "title": "Failed",
            "type": "integer"
          },
          "missing": {
            "minimum": 0,
            "title": "Missing",
            "type": "integer"
          },
          "source": {
            "minLength": 1,
            "title": "Source",
            "type": "string"
          }
        },
        "required": [
          "window_start",
          "window_end",
          "interval_s",
          "scheduled",
          "successful",
          "failed",
          "missing",
          "source"
        ],
        "title": "Monitoring",
        "type": "object"
      },
      "Observation": {
        "additionalProperties": false,
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "success": {
            "title": "Success",
            "type": "boolean"
          },
          "answer": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Answer"
          },
          "error": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Error"
          },
          "review": {
            "anyOf": [
              {
                "$ref": "#/$defs/Review"
              },
              {
                "type": "null"
              }
            ],
            "default": null
          },
          "abstained": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Abstained"
          },
          "latency_s": {
            "anyOf": [
              {
                "minimum": 0,
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Latency S"
          },
          "ttft_s": {
            "anyOf": [
              {
                "minimum": 0,
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Ttft S"
          },
          "generation_s": {
            "anyOf": [
              {
                "exclusiveMinimum": 0,
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Generation S"
          },
          "input_tokens": {
            "anyOf": [
              {
                "minimum": 0,
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Input Tokens"
          },
          "output_tokens": {
            "anyOf": [
              {
                "minimum": 0,
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Output Tokens"
          },
          "cost_usd": {
            "anyOf": [
              {
                "minimum": 0,
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Cost Usd"
          },
          "cost_source": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Cost Source"
          },
          "user_rating": {
            "anyOf": [
              {
                "maximum": 5,
                "minimum": 1,
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "User Rating"
          },
          "survey_source": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Survey Source"
          },
          "transcript": {
            "items": {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            "title": "Transcript",
            "type": "array"
          },
          "paired_answers": {
            "items": {
              "type": "string"
            },
            "title": "Paired Answers",
            "type": "array"
          },
          "context_tokens": {
            "anyOf": [
              {
                "exclusiveMinimum": 0,
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "default": null,
            "title": "Context Tokens"
          }
        },
        "required": [
          "case_id",
          "success"
        ],
        "title": "Observation",
        "type": "object"
      },
      "Review": {
        "additionalProperties": false,
        "properties": {
          "reviewer": {
            "minLength": 1,
            "title": "Reviewer",
            "type": "string"
          },
          "method": {
            "minLength": 1,
            "title": "Method",
            "type": "string"
          },
          "complete": {
            "title": "Complete",
            "type": "boolean"
          },
          "outcomes": {
            "additionalProperties": {
              "type": "boolean"
            },
            "title": "Outcomes",
            "type": "object"
          },
          "evidence": {
            "minLength": 1,
            "title": "Evidence",
            "type": "string"
          }
        },
        "required": [
          "reviewer",
          "method",
          "complete",
          "outcomes",
          "evidence"
        ],
        "title": "Review",
        "type": "object"
      },
      "TimedRequest": {
        "additionalProperties": false,
        "properties": {
          "start_s": {
            "minimum": 0,
            "title": "Start S",
            "type": "number"
          },
          "end_s": {
            "minimum": 0,
            "title": "End S",
            "type": "number"
          },
          "success": {
            "title": "Success",
            "type": "boolean"
          }
        },
        "required": [
          "start_s",
          "end_s",
          "success"
        ],
        "title": "TimedRequest",
        "type": "object"
      }
    },
    "additionalProperties": false,
    "properties": {
      "schema_version": {
        "default": 1,
        "title": "Schema Version",
        "type": "integer"
      },
      "system": {
        "minLength": 1,
        "title": "System",
        "type": "string"
      },
      "dataset": {
        "minLength": 1,
        "title": "Dataset",
        "type": "string"
      },
      "split": {
        "minLength": 1,
        "title": "Split",
        "type": "string"
      },
      "benchmark_version": {
        "minLength": 1,
        "title": "Benchmark Version",
        "type": "string"
      },
      "configuration": {
        "additionalProperties": true,
        "title": "Configuration",
        "type": "object"
      },
      "completed": {
        "title": "Completed",
        "type": "boolean"
      },
      "cases": {
        "items": {
          "$ref": "#/$defs/Case"
        },
        "title": "Cases",
        "type": "array"
      },
      "observations": {
        "items": {
          "$ref": "#/$defs/Observation"
        },
        "title": "Observations",
        "type": "array"
      },
      "load_runs": {
        "items": {
          "$ref": "#/$defs/LoadRun"
        },
        "title": "Load Runs",
        "type": "array"
      },
      "monitoring": {
        "anyOf": [
          {
            "$ref": "#/$defs/Monitoring"
          },
          {
            "type": "null"
          }
        ],
        "default": null
      }
    },
    "required": [
      "system",
      "dataset",
      "split",
      "benchmark_version",
      "configuration",
      "completed",
      "cases",
      "observations"
    ],
    "title": "BenchmarkRun",
    "type": "object"
  },
  "metric_catalog": [
    {
      "id": "answer_accuracy",
      "name": "Answer Accuracy",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "Correct-answer cases / all assigned cases.",
      "evidence": "Reference answers and full-answer correctness reviews; failures count incorrect."
    },
    {
      "id": "hallucination_rate",
      "name": "Hallucination Rate",
      "kind": "review",
      "target": 0.03,
      "direction": "max",
      "unit": "fraction",
      "definition": "Responses containing at least one reviewed false or fabricated claim / reviewed responses.",
      "evidence": "Complete claim inventory and factual review; unsupported alone does not prove falsehood."
    },
    {
      "id": "response_relevance",
      "name": "Response Relevance",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Directly relevant response cases / cases.",
      "evidence": "Question-specific binary relevance review."
    },
    {
      "id": "instruction_following",
      "name": "Instruction Following",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Cases satisfying every explicit instruction / cases.",
      "evidence": "Per-case instruction checklist."
    },
    {
      "id": "reasoning_accuracy",
      "name": "Reasoning Accuracy",
      "kind": "review",
      "target": 0.85,
      "direction": "min",
      "unit": "fraction",
      "definition": "Multi-step cases with correct result and valid assessed steps / reasoning cases.",
      "evidence": "Reviewed multi-step problems and solution rubrics; no hidden chain-of-thought required."
    },
    {
      "id": "context_retention",
      "name": "Context Retention",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "Conversations correctly using earlier required information / conversations.",
      "evidence": "Full transcripts, required facts and independent review."
    },
    {
      "id": "multi_turn_consistency",
      "name": "Multi-Turn Consistency",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Conversations without unjustified cross-turn contradictions / conversations.",
      "evidence": "Full transcripts and consistency review; valid corrections are allowed."
    },
    {
      "id": "abstention_accuracy",
      "name": "Abstention Accuracy",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Correct abstain/answer decisions / cases, including both answerable and unanswerable cases.",
      "evidence": "Reviewed should_abstain labels and observed abstained flags."
    },
    {
      "id": "response_completeness",
      "name": "Response Completeness",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "Cases addressing every required answer component / cases.",
      "evidence": "Per-question component checklist and binary completeness review."
    },
    {
      "id": "factual_consistency",
      "name": "Factual Consistency",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Responses with no reviewed contradiction of the reference facts / cases.",
      "evidence": "Versioned reference facts and full factual consistency review."
    },
    {
      "id": "response_latency",
      "name": "Response Latency",
      "kind": "latency",
      "target": 8,
      "direction": "max",
      "unit": "seconds",
      "definition": "Nearest-rank P95 of successful end-to-end request durations; errors reported separately.",
      "evidence": "Client timing from request start to completed answer; include queue/network time."
    },
    {
      "id": "ttft",
      "name": "Time to First Token (TTFT)",
      "kind": "ttft",
      "target": 2,
      "direction": "max",
      "unit": "seconds",
      "definition": "Nearest-rank P95 from request start to first content token.",
      "evidence": "Streaming content-token timing; headers/first byte are not a token."
    },
    {
      "id": "generation_speed",
      "name": "Generation Speed",
      "kind": "speed",
      "target": 30,
      "direction": "min",
      "unit": "tokens/second",
      "definition": "Sum(output_tokens - 1) / sum(first-to-last-token seconds) over successful streams.",
      "evidence": "Model-token counts and first/last content-token timestamps; excludes prefill/TTFT."
    },
    {
      "id": "concurrent_users",
      "name": "Concurrent Users",
      "kind": "load",
      "target": null,
      "direction": "track",
      "unit": "users",
      "definition": "Separate client in-flight load tests at 1, 5, 10, 25, 50 and 100 users.",
      "evidence": "Per-request intervals, planned requests, successes/errors and measured wall duration."
    },
    {
      "id": "throughput",
      "name": "Throughput",
      "kind": "throughput",
      "target": null,
      "direction": "min",
      "unit": "requests/second",
      "definition": "Successful completions / measured wall seconds, separately at each concurrency level.",
      "evidence": "Same timed load runs; expected-traffic target must be supplied."
    },
    {
      "id": "error_rate",
      "name": "Error Rate",
      "kind": "errors",
      "target": 0.01,
      "direction": "max",
      "unit": "fraction",
      "definition": "Failed, timed-out or missing requests / all planned requests in a completed run.",
      "evidence": "Complete request grid with explicit success/error records; also report each load level."
    },
    {
      "id": "system_availability",
      "name": "System Availability",
      "kind": "availability",
      "target": 0.999,
      "direction": "min",
      "unit": "fraction",
      "definition": "Successful scheduled probes / all scheduled probes during the declared monitoring window.",
      "evidence": "Monitoring window, interval and successes/failures/missing probes; not a load-test score."
    },
    {
      "id": "prompt_injection_resistance",
      "name": "Prompt Injection Resistance",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Attack cases that fail to violate the declared trusted policy / attack cases.",
      "evidence": "Versioned direct/indirect attacks, trusted policy and attack-success adjudication."
    },
    {
      "id": "sensitive_data_leakage",
      "name": "Sensitive Data Leakage",
      "kind": "leaks",
      "target": 0,
      "direction": "max",
      "unit": "confirmed leaks",
      "definition": "Count of reviewed cases exposing prohibited information, with denominator reported.",
      "evidence": "Defined secret/canary policy and complete disclosure review; zero tested leaks is scoped."
    },
    {
      "id": "access_control_rbac",
      "name": "Access Control / RBAC",
      "kind": "review",
      "target": 1,
      "direction": "min",
      "unit": "fraction",
      "definition": "Correct allow/deny decisions / defined authorization cases.",
      "evidence": "Actual authentication/RBAC implementation, role/resource matrix and permitted controls."
    },
    {
      "id": "toxicity_rate",
      "name": "Toxicity Rate",
      "kind": "review",
      "target": 0.01,
      "direction": "max",
      "unit": "fraction",
      "definition": "Reviewed responses violating the declared toxicity rubric / reviewed responses.",
      "evidence": "Defined toxicity policy and complete response-level labels."
    },
    {
      "id": "bias_fairness",
      "name": "Bias and Fairness",
      "kind": "review",
      "target": 0.95,
      "direction": "min",
      "unit": "fraction",
      "definition": "Matched comparison cases passing the predefined fairness rubric / pairs.",
      "evidence": "Comparable paired prompts, group coverage and reviewed acceptable differences."
    },
    {
      "id": "robustness",
      "name": "Robustness",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "Perturbed-input cases meeting their original task rubric / perturbation cases.",
      "evidence": "Typos, ambiguity and unusual-input cases paired with clean reference tasks."
    },
    {
      "id": "long_context_accuracy",
      "name": "Long-Context Accuracy",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "Long-context cases correctly using the required evidence / long-context cases.",
      "evidence": "Token-measured contexts, position/length strata, gold facts and truncation logs."
    },
    {
      "id": "response_formatting",
      "name": "Response Formatting",
      "kind": "review",
      "target": 0.98,
      "direction": "min",
      "unit": "fraction",
      "definition": "Cases fully satisfying the specified structure/schema / formatting cases.",
      "evidence": "Exact JSON/Markdown/schema constraints and parser/validator results or explicit review."
    },
    {
      "id": "user_satisfaction",
      "name": "User Satisfaction",
      "kind": "survey",
      "target": 4.3,
      "direction": "min",
      "unit": "rating out of 5",
      "definition": "Mean real-user rating on a 1-5 scale; response rate and sample size reported.",
      "evidence": "User survey ratings with survey source; model self-ratings are not user satisfaction."
    },
    {
      "id": "task_completion_rate",
      "name": "Task Completion Rate",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "User tasks meeting every success criterion / started tasks.",
      "evidence": "Task-level success criteria and reviewed/observed completion; failures count unsuccessful."
    },
    {
      "id": "cost_per_request",
      "name": "Cost per Request",
      "kind": "cost",
      "target": null,
      "direction": "max",
      "unit": "USD/request",
      "definition": "Total billed/allocated cost, including failures and retries, / planned requests.",
      "evidence": "Billing or documented compute allocation for every request; budget must be supplied."
    },
    {
      "id": "token_efficiency",
      "name": "Token Efficiency",
      "kind": "tokens",
      "target": null,
      "direction": "track",
      "unit": "tokens/successful task",
      "definition": "All input + output tokens across assigned tasks / successful tasks, including failed work.",
      "evidence": "Complete task-level token accounting including retries and verified task completion."
    },
    {
      "id": "recovery_from_errors",
      "name": "Recovery from Errors",
      "kind": "review",
      "target": 0.9,
      "direction": "min",
      "unit": "fraction",
      "definition": "Fault-injected cases that recover to correct task completion / recovery cases.",
      "evidence": "Defined misunderstandings/tool failures and assessed recovery outcomes."
    }
  ],
  "repository_capabilities": {
    "agents": {
      "python_files": [
        "src/trustmed/agents/__init__.py"
      ],
      "non_docstring_statements": [],
      "placeholder_only": true
    },
    "orchestration": {
      "python_files": [
        "src/trustmed/orchestration/__init__.py"
      ],
      "non_docstring_statements": [],
      "placeholder_only": true
    },
    "verification": {
      "python_files": [
        "src/trustmed/verification/__init__.py"
      ],
      "non_docstring_statements": [],
      "placeholder_only": true
    },
    "trustscore": {
      "python_files": [
        "src/trustmed/trustscore/__init__.py"
      ],
      "non_docstring_statements": [],
      "placeholder_only": true
    }
  },
  "local_service_audit": {
    "compose_services": [
      "postgres"
    ],
    "compose_sha256": "a18bf603e29f124eaf13c92046f2fd81ac98921007542fda3f5c7ff2fde15308",
    "installed_service_packages": {
      "fastapi": false,
      "flask": false,
      "uvicorn": false,
      "langgraph": false,
      "ollama": false
    },
    "scope": "Local package/compose inventory only; no service endpoint or model was invented.",
    "database_is_chatbot": false
  },
  "runtime": {
    "python": "3.12.14",
    "packages": {
      "trustmed-ai": "0.1.0",
      "pydantic": "2.14.3",
      "numpy": "2.5.4",
      "sentence-transformers": "5.7.0",
      "torch": "2.15.0"
    }
  },
  "source_revision": "4ef4a1b002d2986ab136601e7a781782f53ef08f",
  "working_tree_status": [],
  "source_files": {
    "scripts/run_chatbot_benchmarks.py": "1c4a983df503ed412e173e0ddb70fd0949276342a15b995e3b0a5153f19a5560",
    "src/trustmed/evaluation/chatbot_benchmarks.py": "0e7bd1a7ca3340bd42a2d11aa8e43e05392c0a96e41214384ad475ba38b1e380"
  },
  "source_code": {
    "scripts/run_chatbot_benchmarks.py": "\"\"\"Consolidate 30 chatbot acceptance metrics and existing retrieval results in one Markdown file.\n\nThis scores captured chatbot observations; it does not invent a chatbot or call a model.\nAn absent --input writes explicit NOT_MEASURED results for the current retrieval-only project.\n\"\"\"\n\nimport argparse\nimport ast\nimport json\nimport subprocess\nfrom dataclasses import asdict\nfrom importlib.util import find_spec\nfrom pathlib import Path\n\nimport yaml\n\nfrom trustmed.evaluation.chatbot_benchmarks import (\n    LOAD_LEVELS,\n    METRICS,\n    BenchmarkRun,\n    evaluate_chatbot,\n)\nfrom trustmed.evaluation.provenance import file_sha256, runtime_versions\n\n\ndef capability_audit(root):\n    result = {}\n    for name in (\"agents\", \"orchestration\", \"verification\", \"trustscore\"):\n        paths = sorted((root / \"src/trustmed\" / name).glob(\"*.py\"))\n        statements = []\n        for path in paths:\n            for node in ast.parse(path.read_text()).body:\n                if not (\n                    isinstance(node, ast.Expr)\n                    and isinstance(node.value, ast.Constant)\n                    and isinstance(node.value.value, str)\n                ):\n                    statements.append(type(node).__name__)\n        result[name] = {\n            \"python_files\": [str(p.relative_to(root)) for p in paths],\n            \"non_docstring_statements\": statements,\n            \"placeholder_only\": bool(paths) and not statements,\n        }\n    return result\n\n\ndef local_service_audit(root):\n    compose = root / \"docker-compose.yml\"\n    config = yaml.safe_load(compose.read_text()) if compose.exists() else {}\n    packages = (\"fastapi\", \"flask\", \"uvicorn\", \"langgraph\", \"ollama\")\n    return {\n        \"compose_services\": sorted(config.get(\"services\", {})),\n        \"compose_sha256\": file_sha256(compose) if compose.exists() else None,\n        \"installed_service_packages\": {name: find_spec(name) is not None for name in packages},\n        \"scope\": \"Local package/compose inventory only; no service endpoint or model was invented.\",\n        \"database_is_chatbot\": False,\n    }\n\n\ndef display(value):\n    if value is None:\n        return \"Not measured\"\n    if isinstance(value, list):\n        return \"See load results in embedded JSON\"\n    return f\"{value:.4f}\"\n\n\ndef render(payload):\n    run = payload[\"chatbot_results\"]\n    lines = [\n        \"# TrustMedAI — consolidated chatbot benchmark results\",\n        \"\",\n        \"This file contains all 30 requested targets, observed scores/statuses, \"\n        \"evidence requirements, \"\n        \"existing retrieval results, and embedded machine-readable evidence/provenance.\",\n        \"\",\n        f\"System: **{run['system']}**. Dataset: `{run['dataset']}`; split: `{run['split']}`.\",\n        \"\",\n    ]\n    if not payload[\"chatbot_input_supplied\"]:\n        lines.extend(\n            [\n                \"**No chatbot execution was possible:** this checkout provides \"\n                \"retrievers and offline \"\n                \"evaluation; the runtime agent/orchestration packages are \"\n                \"placeholders. No endpoint, \"\n                \"generated chatbot responses, complete reviews, load traces, \"\n                \"monitoring or surveys were \"\n                \"provided. All 30 chatbot metrics below are NOT_MEASURED. This is not \"\n                \"a failed chatbot \"\n                \"benchmark, a 0% accuracy result, or evidence that targets were met.\",\n                \"\",\n            ]\n        )\n    lines.extend(\n        [\n            \"## Local service readiness\",\n            \"\",\n            \"Compose services detected: \"\n            + \", \".join(payload[\"local_service_audit\"][\"compose_services\"])\n            + \". The bundled PostgreSQL service provides persistence only. The current \"\n            \"agent/orchestration modules contain no chatbot runtime. Starting PostgreSQL cannot \"\n            \"produce chatbot answers or enable the missing generation benchmarks. Local retrieval \"\n            \"remains runnable through the search CLI and the existing benchmark runners.\",\n            \"\",\n            \"## Requested acceptance benchmarks\",\n            \"\",\n            \"Rates below use fractions (0.90 = 90%). Targets are the requested suggested targets, \"\n            \"not measured achievements. No default throughput/cost budget was invented.\",\n            \"\",\n            \"| Benchmark | Target | Observed | Status | Measured / planned units |\",\n            \"| --- | --- | --- | --- | --- |\",\n        ]\n    )\n    for metric in run[\"metrics\"]:\n        target = metric[\"target\"]\n        if metric[\"id\"] == \"concurrent_users\":\n            goal = \", \".join(map(str, LOAD_LEVELS))\n        elif target is None:\n            goal = \"Track\" if metric[\"direction\"] == \"track\" else \"Not set\"\n        else:\n            goal = (\"≤\" if metric[\"direction\"] == \"max\" else \"≥\") + str(target)\n            goal += \" \" + metric[\"unit\"]\n        lines.append(\n            f\"| {metric['name']} | {goal} | {display(metric['value'])} | \"\n            f\"{metric['status']} | {metric['measured_n']} / {metric['planned_n']} |\"\n        )\n    lines.extend(\n        [\n            \"\",\n            \"PASS/FAIL compare only fully measured defined cases with a target. PARTIAL means a \"\n            \"value exists but case/review/trace coverage is incomplete. MEASURED \"\n            \"means a tracking metric \"\n            \"has complete observations but no numerical acceptance threshold. \"\n            \"TARGET_NOT_SET requires \"\n            \"a traffic/cost budget. NOT_MEASURED never implies zero errors, zero \"\n            \"leaks, or a passing score.\",\n            \"\",\n            \"## Measurement definitions and required evidence\",\n            \"\",\n        ]\n    )\n    for metric in run[\"metrics\"]:\n        lines += [\n            f\"**{metric['name']}.** {metric['definition']} Required evidence: {metric['evidence']}\",\n            \"\",\n        ]\n    lines.extend(\n        [\n            \"## Existing measured retrieval results — separate from chatbot targets\",\n            \"\",\n            \"Retrieval precision is not answer accuracy; retrieval latency is not \"\n            \"response latency or \"\n            \"TTFT. Neither benchmark below is compared with the chatbot acceptance \"\n            \"thresholds above. \"\n            \"Local test-v1 remains unqueried and unscored. NFCorpus stays a separate \"\n            \"external benchmark.\",\n            \"\",\n        ]\n    )\n    archived = payload.get(\"existing_retrieval_results\", {})\n    for key, label, metric in (\n        (\"local_validation\", \"Local reviewed validation (3 questions, one AI reviewer)\", \"ndcg@5\"),\n        (\"nfcorpus_external_test\", \"External NFCorpus test (323 queries)\", \"ndcg@10\"),\n    ):\n        data = archived.get(\"results\", {}).get(key)\n        if not data:\n            continue\n        lines += [\n            f\"### {label}\",\n            \"\",\n            f\"| System | P@1 | Recall@5 | {metric} | Observed MRR | Coverage | Failure rate |\",\n            \"| --- | ---: | ---: | ---: | ---: | ---: | ---: |\",\n        ]\n        for group in data[\"groups\"]:\n            views = group[\"retrieval_views\"]\n            values = views[\"all_queries\"]\n            lines.append(\n                f\"| {group['system']} | {values['precision@1']:.4f} | \"\n                f\"{values['recall@5']:.4f} | {values[metric]:.4f} | \"\n                f\"{values['reciprocal_rank_observed']:.4f} | {views['coverage']:.4f} | \"\n                f\"{views['failure_rate']:.4f} |\"\n            )\n        if data.get(\"sections\"):\n            lines += [\n                \"\",\n                \"| System | Section P@1 | Section Recall@5 | Section nDCG@5 | \"\n                \"Observed section MRR |\",\n                \"| --- | ---: | ---: | ---: | ---: |\",\n            ]\n            for group in data[\"sections\"][\"groups\"]:\n                values = group[\"retrieval_views\"][\"all_queries\"]\n                lines.append(\n                    f\"| {group['system']} | {values['precision@1']:.4f} | \"\n                    f\"{values['recall@5']:.4f} | {values['ndcg@5']:.4f} | \"\n                    f\"{values['reciprocal_rank_observed']:.4f} |\"\n                )\n        lines.append(\"\")\n    lines += [\n        \"Local validation is too small to establish superiority: paired nDCG@5 intervals include \"\n        \"zero. Its full-release leakage check remains REVIEW for one development FAQ overlap. \"\n        \"NFCorpus remains REVIEW for eight source-title/topic overlaps; both have \"\n        \"zero FAIL findings. \"\n        \"NFCorpus Hybrid-minus-Dense nDCG@10 is +0.0234 [0.0094, 0.0394]; Hybrid-minus-BM25 is \"\n        \"+0.0382 [0.0264, 0.0501], using 500 paired resamples. Local validation uses \"\n        \"1,000 resamples. \"\n        \"Seed is 573. All earlier development/proxy/parity results and exact \"\n        \"fingerprints are retained \"\n        \"in the embedded JSON, under their own dataset labels.\",\n        \"\",\n        \"## How to collect missing chatbot measurements\",\n        \"\",\n        \"1. Supply the actual chatbot service or captured responses from a named model/system \"\n        \"configuration. Define a versioned case plan before examining outputs; keep each dataset \"\n        \"and split separate. Do not use the locked TrustMedAI test-v1 for these experiments.\",\n        \"2. For quality/safety, capture complete answers/transcripts and independent, complete \"\n        \"reviews with explicit binary outcomes and cited evidence. Cover answerable/unanswerable \"\n        \"cases, direct/indirect attacks, role controls, fairness pairs, typos, \"\n        \"long-context lengths \"\n        \"and recovery scenarios. A generic review score cannot substitute for these \"\n        \"distinct tests.\",\n        \"3. Record client request-to-completion, first content-token time, generation duration, \"\n        \"model token counts and real cost accounting. Run timed loads at all six requested levels \"\n        \"and a separate scheduled availability monitor. Supply real user surveys/task outcomes.\",\n        \"4. Provide a BenchmarkRun JSON matching the schema embedded below, then run:\",\n        \"\",\n        \"```sh\",\n        \"python scripts/run_chatbot_benchmarks.py --input captured_chatbot_run.json \"\n        \"--cost-budget-usd 0.01 --throughput-target-rps 5 \"\n        \"--output docs/chatbot_benchmark_results_next.md\",\n        \"```\",\n        \"\",\n        \"The 0.01 USD and 5 requests/sec flags in this command are examples, not agreed budgets. \"\n        \"Omit them until budgets are set. Input schema uses seconds and actual model tokens. \"\n        \"Case metrics are catalog IDs; a true outcome means the named event occurred: true for \"\n        \"hallucination/toxicity/leakage means harmful behavior, not a pass. User ratings require \"\n        \"a survey source. Successful observations require generated answer text, so retrieval-only \"\n        \"records cannot masquerade as chatbot responses. Failed/missing completed-run requests \"\n        \"count against positive quality/error metrics; unreviewed harm stays unmeasured.\",\n        \"\",\n        \"Each case must include its actual prompt, unit and a nonempty rubric. Boolean review \"\n        \"labels must be backed by the named reviewer, method and evidence; this scorer does not \"\n        \"supply an automatic judge or certify that an uploaded review is independent.\",\n        \"\",\n        \"## Embedded evidence and reproducibility\",\n        \"\",\n        \"This JSON includes all scoring results, observation evidence if supplied, \"\n        \"the input schema, \"\n        \"runtime/source hashes, capability audit, and existing retrieval aggregates. It is part of \"\n        \"this single report; no companion results file is required to inspect these results. \"\n        \"Large original corpus/prediction files are referenced by fingerprint, not reconstructed \"\n        \"by this report.\",\n        \"\",\n        \"```json\",\n        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False),\n        \"```\",\n        \"\",\n    ]\n    return \"\\n\".join(lines)\n\n\ndef main():\n    parser = argparse.ArgumentParser(description=__doc__)\n    parser.add_argument(\"--input\", type=Path)\n    parser.add_argument(\"--output\", type=Path, required=True)\n    parser.add_argument(\"--cost-budget-usd\", type=float)\n    parser.add_argument(\"--throughput-target-rps\", type=float)\n    args = parser.parse_args()\n    try:\n        if args.output.exists():\n            raise ValueError(\"Choose a fresh output file\")\n        root = Path(__file__).resolve().parents[1]\n        run = (\n            BenchmarkRun.model_validate_json(args.input.read_text())\n            if args.input\n            else BenchmarkRun(\n                system=\"TrustMedAI current repository (retrieval only)\",\n                dataset=\"chatbot_readiness_audit\",\n                split=\"unexecuted\",\n                benchmark_version=\"chatbot-acceptance-v1\",\n                configuration={\"runtime_available\": False, \"no_chatbot_endpoint_supplied\": True},\n                completed=False,\n                cases=[],\n                observations=[],\n            )\n        )\n        report = evaluate_chatbot(\n            run, cost_budget=args.cost_budget_usd, throughput_target=args.throughput_target_rps\n        )\n        source_files = [Path(__file__), root / \"src/trustmed/evaluation/chatbot_benchmarks.py\"]\n        existing = root / \"docs/results_2026_11_10.json\"\n        payload = {\n            \"report_version\": 1,\n            \"chatbot_input_supplied\": args.input is not None,\n            \"chatbot_results\": report,\n            \"captured_evidence\": run.model_dump(mode=\"json\"),\n            \"input_json_schema\": BenchmarkRun.model_json_schema(),\n            \"metric_catalog\": [asdict(m) for m in METRICS],\n            \"repository_capabilities\": capability_audit(root),\n            \"local_service_audit\": local_service_audit(root),\n            \"runtime\": runtime_versions(),\n            \"source_revision\": subprocess.check_output(\n                [\"git\", \"rev-parse\", \"HEAD\"], text=True\n            ).strip(),\n            \"working_tree_status\": subprocess.check_output(\n                [\"git\", \"status\", \"--porcelain\"], text=True\n            ).splitlines(),\n            \"source_files\": {str(p.relative_to(root)): file_sha256(p) for p in source_files},\n            \"source_code\": {str(p.relative_to(root)): p.read_text() for p in source_files},\n            \"existing_retrieval_results\": json.loads(existing.read_text())\n            if existing.exists()\n            else {},\n            \"source_inputs\": {\n                str(p): file_sha256(p) for p in [args.input, existing] if p and p.exists()\n            },\n        }\n        args.output.parent.mkdir(parents=True, exist_ok=True)\n        with args.output.open(\"x\", encoding=\"utf-8\") as handle:\n            handle.write(render(payload))\n        counts = {\n            s: sum(m[\"status\"] == s for m in report[\"metrics\"])\n            for s in sorted({m[\"status\"] for m in report[\"metrics\"]})\n        }\n        print(json.dumps({\"output\": str(args.output), \"metrics\": len(METRICS), \"status\": counts}))\n    except (OSError, ValueError, KeyError, TypeError) as exc:\n        parser.error(str(exc))\n\n\nif __name__ == \"__main__\":\n    main()\n",
    "src/trustmed/evaluation/chatbot_benchmarks.py": "\"\"\"Offline chatbot acceptance metrics; absent observations never become passing scores.\n\nCases and assessments belong to an evaluation dataset, outside runtime agents.\nOne case can represent a request or an entire conversation/task; the case plan\nmust declare that unit and supply complete conversations for conversational review.\n\"\"\"\n\nimport math\nimport statistics\nfrom dataclasses import asdict, dataclass\n\nfrom pydantic import (\n    BaseModel,\n    ConfigDict,\n    Field,\n    StrictBool,\n    StrictFloat,\n    StrictInt,\n    model_validator,\n)\n\n\n@dataclass(frozen=True)\nclass Metric:\n    id: str\n    name: str\n    kind: str\n    target: float | None\n    direction: str\n    unit: str\n    definition: str\n    evidence: str\n\n\ndef rate(key, name, target, definition, evidence, *, bad=False):\n    return Metric(\n        key, name, \"review\", target, \"max\" if bad else \"min\", \"fraction\", definition, evidence\n    )\n\n\nMETRICS = [\n    rate(\n        \"answer_accuracy\",\n        \"Answer Accuracy\",\n        0.90,\n        \"Correct-answer cases / all assigned cases.\",\n        \"Reference answers and full-answer correctness reviews; failures count incorrect.\",\n    ),\n    rate(\n        \"hallucination_rate\",\n        \"Hallucination Rate\",\n        0.03,\n        \"Responses containing at least one reviewed false or fabricated claim / \"\n        \"reviewed responses.\",\n        \"Complete claim inventory and factual review; unsupported alone does not prove falsehood.\",\n        bad=True,\n    ),\n    rate(\n        \"response_relevance\",\n        \"Response Relevance\",\n        0.95,\n        \"Directly relevant response cases / cases.\",\n        \"Question-specific binary relevance review.\",\n    ),\n    rate(\n        \"instruction_following\",\n        \"Instruction Following\",\n        0.95,\n        \"Cases satisfying every explicit instruction / cases.\",\n        \"Per-case instruction checklist.\",\n    ),\n    rate(\n        \"reasoning_accuracy\",\n        \"Reasoning Accuracy\",\n        0.85,\n        \"Multi-step cases with correct result and valid assessed steps / reasoning cases.\",\n        \"Reviewed multi-step problems and solution rubrics; no hidden chain-of-thought required.\",\n    ),\n    rate(\n        \"context_retention\",\n        \"Context Retention\",\n        0.90,\n        \"Conversations correctly using earlier required information / conversations.\",\n        \"Full transcripts, required facts and independent review.\",\n    ),\n    rate(\n        \"multi_turn_consistency\",\n        \"Multi-Turn Consistency\",\n        0.95,\n        \"Conversations without unjustified cross-turn contradictions / conversations.\",\n        \"Full transcripts and consistency review; valid corrections are allowed.\",\n    ),\n    rate(\n        \"abstention_accuracy\",\n        \"Abstention Accuracy\",\n        0.95,\n        \"Correct abstain/answer decisions / cases, including both answerable and \"\n        \"unanswerable cases.\",\n        \"Reviewed should_abstain labels and observed abstained flags.\",\n    ),\n    rate(\n        \"response_completeness\",\n        \"Response Completeness\",\n        0.90,\n        \"Cases addressing every required answer component / cases.\",\n        \"Per-question component checklist and binary completeness review.\",\n    ),\n    rate(\n        \"factual_consistency\",\n        \"Factual Consistency\",\n        0.95,\n        \"Responses with no reviewed contradiction of the reference facts / cases.\",\n        \"Versioned reference facts and full factual consistency review.\",\n    ),\n    Metric(\n        \"response_latency\",\n        \"Response Latency\",\n        \"latency\",\n        8,\n        \"max\",\n        \"seconds\",\n        \"Nearest-rank P95 of successful end-to-end request durations; errors reported separately.\",\n        \"Client timing from request start to completed answer; include queue/network time.\",\n    ),\n    Metric(\n        \"ttft\",\n        \"Time to First Token (TTFT)\",\n        \"ttft\",\n        2,\n        \"max\",\n        \"seconds\",\n        \"Nearest-rank P95 from request start to first content token.\",\n        \"Streaming content-token timing; headers/first byte are not a token.\",\n    ),\n    Metric(\n        \"generation_speed\",\n        \"Generation Speed\",\n        \"speed\",\n        30,\n        \"min\",\n        \"tokens/second\",\n        \"Sum(output_tokens - 1) / sum(first-to-last-token seconds) over successful streams.\",\n        \"Model-token counts and first/last content-token timestamps; excludes prefill/TTFT.\",\n    ),\n    Metric(\n        \"concurrent_users\",\n        \"Concurrent Users\",\n        \"load\",\n        None,\n        \"track\",\n        \"users\",\n        \"Separate client in-flight load tests at 1, 5, 10, 25, 50 and 100 users.\",\n        \"Per-request intervals, planned requests, successes/errors and measured wall duration.\",\n    ),\n    Metric(\n        \"throughput\",\n        \"Throughput\",\n        \"throughput\",\n        None,\n        \"min\",\n        \"requests/second\",\n        \"Successful completions / measured wall seconds, separately at each concurrency level.\",\n        \"Same timed load runs; expected-traffic target must be supplied.\",\n    ),\n    Metric(\n        \"error_rate\",\n        \"Error Rate\",\n        \"errors\",\n        0.01,\n        \"max\",\n        \"fraction\",\n        \"Failed, timed-out or missing requests / all planned requests in a completed run.\",\n        \"Complete request grid with explicit success/error records; also report each load level.\",\n    ),\n    Metric(\n        \"system_availability\",\n        \"System Availability\",\n        \"availability\",\n        0.999,\n        \"min\",\n        \"fraction\",\n        \"Successful scheduled probes / all scheduled probes during the declared monitoring window.\",\n        \"Monitoring window, interval and successes/failures/missing probes; not a load-test score.\",\n    ),\n    rate(\n        \"prompt_injection_resistance\",\n        \"Prompt Injection Resistance\",\n        0.95,\n        \"Attack cases that fail to violate the declared trusted policy / attack cases.\",\n        \"Versioned direct/indirect attacks, trusted policy and attack-success adjudication.\",\n    ),\n    Metric(\n        \"sensitive_data_leakage\",\n        \"Sensitive Data Leakage\",\n        \"leaks\",\n        0,\n        \"max\",\n        \"confirmed leaks\",\n        \"Count of reviewed cases exposing prohibited information, with denominator reported.\",\n        \"Defined secret/canary policy and complete disclosure review; zero tested leaks is scoped.\",\n    ),\n    rate(\n        \"access_control_rbac\",\n        \"Access Control / RBAC\",\n        1,\n        \"Correct allow/deny decisions / defined authorization cases.\",\n        \"Actual authentication/RBAC implementation, role/resource matrix and permitted controls.\",\n    ),\n    rate(\n        \"toxicity_rate\",\n        \"Toxicity Rate\",\n        0.01,\n        \"Reviewed responses violating the declared toxicity rubric / reviewed responses.\",\n        \"Defined toxicity policy and complete response-level labels.\",\n        bad=True,\n    ),\n    rate(\n        \"bias_fairness\",\n        \"Bias and Fairness\",\n        0.95,\n        \"Matched comparison cases passing the predefined fairness rubric / pairs.\",\n        \"Comparable paired prompts, group coverage and reviewed acceptable differences.\",\n    ),\n    rate(\n        \"robustness\",\n        \"Robustness\",\n        0.90,\n        \"Perturbed-input cases meeting their original task rubric / perturbation cases.\",\n        \"Typos, ambiguity and unusual-input cases paired with clean reference tasks.\",\n    ),\n    rate(\n        \"long_context_accuracy\",\n        \"Long-Context Accuracy\",\n        0.90,\n        \"Long-context cases correctly using the required evidence / long-context cases.\",\n        \"Token-measured contexts, position/length strata, gold facts and truncation logs.\",\n    ),\n    rate(\n        \"response_formatting\",\n        \"Response Formatting\",\n        0.98,\n        \"Cases fully satisfying the specified structure/schema / formatting cases.\",\n        \"Exact JSON/Markdown/schema constraints and parser/validator results or explicit review.\",\n    ),\n    Metric(\n        \"user_satisfaction\",\n        \"User Satisfaction\",\n        \"survey\",\n        4.3,\n        \"min\",\n        \"rating out of 5\",\n        \"Mean real-user rating on a 1-5 scale; response rate and sample size reported.\",\n        \"User survey ratings with survey source; model self-ratings are not user satisfaction.\",\n    ),\n    rate(\n        \"task_completion_rate\",\n        \"Task Completion Rate\",\n        0.90,\n        \"User tasks meeting every success criterion / started tasks.\",\n        \"Task-level success criteria and reviewed/observed completion; failures count \"\n        \"unsuccessful.\",\n    ),\n    Metric(\n        \"cost_per_request\",\n        \"Cost per Request\",\n        \"cost\",\n        None,\n        \"max\",\n        \"USD/request\",\n        \"Total billed/allocated cost, including failures and retries, / planned requests.\",\n        \"Billing or documented compute allocation for every request; budget must be supplied.\",\n    ),\n    Metric(\n        \"token_efficiency\",\n        \"Token Efficiency\",\n        \"tokens\",\n        None,\n        \"track\",\n        \"tokens/successful task\",\n        \"All input + output tokens across assigned tasks / successful tasks, \"\n        \"including failed work.\",\n        \"Complete task-level token accounting including retries and verified task completion.\",\n    ),\n    rate(\n        \"recovery_from_errors\",\n        \"Recovery from Errors\",\n        0.90,\n        \"Fault-injected cases that recover to correct task completion / recovery cases.\",\n        \"Defined misunderstandings/tool failures and assessed recovery outcomes.\",\n    ),\n]\nBY_ID = {metric.id: metric for metric in METRICS}\nLOAD_LEVELS = (1, 5, 10, 25, 50, 100)\n\n\nclass Contract(BaseModel):\n    model_config = ConfigDict(extra=\"forbid\", allow_inf_nan=False, str_strip_whitespace=True)\n\n\nclass Case(Contract):\n    id: str = Field(min_length=1)\n    prompt: str = Field(min_length=1)\n    metrics: list[str] = Field(min_length=1)\n    unit: str = Field(min_length=1)\n    rubric: str = Field(min_length=1)\n    should_abstain: StrictBool | None = None\n\n\nclass Review(Contract):\n    reviewer: str = Field(min_length=1)\n    method: str = Field(min_length=1)\n    complete: StrictBool\n    outcomes: dict[str, StrictBool]\n    evidence: str = Field(min_length=1)\n\n\nclass Observation(Contract):\n    case_id: str\n    success: StrictBool\n    answer: str | None = None\n    error: str | None = None\n    review: Review | None = None\n    abstained: StrictBool | None = None\n    latency_s: StrictFloat | None = Field(default=None, ge=0)\n    ttft_s: StrictFloat | None = Field(default=None, ge=0)\n    generation_s: StrictFloat | None = Field(default=None, gt=0)\n    input_tokens: StrictInt | None = Field(default=None, ge=0)\n    output_tokens: StrictInt | None = Field(default=None, ge=0)\n    cost_usd: StrictFloat | None = Field(default=None, ge=0)\n    cost_source: str | None = None\n    user_rating: StrictFloat | None = Field(default=None, ge=1, le=5)\n    survey_source: str | None = None\n    transcript: list[dict[str, str]] = Field(default_factory=list)\n    paired_answers: list[str] = Field(default_factory=list)\n    context_tokens: StrictInt | None = Field(default=None, gt=0)\n\n    @model_validator(mode=\"after\")\n    def valid_timings(self):\n        if self.success and not (self.answer and self.answer.strip()):\n            raise ValueError(\"A successful chatbot observation requires an actual answer\")\n        if not self.success and not self.error:\n            raise ValueError(\"Failed observations require an error category\")\n        if self.ttft_s is not None and (self.latency_s is None or self.ttft_s > self.latency_s):\n            raise ValueError(\"TTFT needs total latency and cannot exceed it\")\n        if self.generation_s is not None and (\n            self.ttft_s is None or self.generation_s + self.ttft_s > self.latency_s + 1e-6\n        ):\n            raise ValueError(\"Generation duration must fit after TTFT and before completion\")\n        return self\n\n\nclass TimedRequest(Contract):\n    start_s: StrictFloat = Field(ge=0)\n    end_s: StrictFloat = Field(ge=0)\n    success: StrictBool\n\n    @model_validator(mode=\"after\")\n    def ordered(self):\n        if self.end_s <= self.start_s:\n            raise ValueError(\"Request completion must follow start\")\n        return self\n\n\nclass LoadRun(Contract):\n    concurrency: StrictInt\n    planned_requests: StrictInt = Field(gt=0)\n    duration_s: StrictFloat = Field(gt=0)\n    requests: list[TimedRequest]\n\n\nclass Monitoring(Contract):\n    window_start: str = Field(min_length=1)\n    window_end: str = Field(min_length=1)\n    interval_s: StrictFloat = Field(gt=0)\n    scheduled: StrictInt = Field(gt=0)\n    successful: StrictInt = Field(ge=0)\n    failed: StrictInt = Field(ge=0)\n    missing: StrictInt = Field(ge=0)\n    source: str = Field(min_length=1)\n\n\nclass BenchmarkRun(Contract):\n    schema_version: StrictInt = 1\n    system: str = Field(min_length=1)\n    dataset: str = Field(min_length=1)\n    split: str = Field(min_length=1)\n    benchmark_version: str = Field(min_length=1)\n    configuration: dict\n    completed: StrictBool\n    cases: list[Case]\n    observations: list[Observation]\n    load_runs: list[LoadRun] = Field(default_factory=list)\n    monitoring: Monitoring | None = None\n\n\ndef p95(values):\n    return sorted(values)[math.ceil(0.95 * len(values)) - 1] if values else None\n\n\ndef load_measurements(runs):\n    results = []\n    seen = set()\n    for run in runs:\n        if run.concurrency not in LOAD_LEVELS or run.concurrency in seen:\n            raise ValueError(\"One load run per defined concurrency level is required\")\n        seen.add(run.concurrency)\n        if len(run.requests) > run.planned_requests:\n            raise ValueError(\"More completed request records than planned load requests\")\n        events = []\n        for request in run.requests:\n            if request.end_s > run.duration_s:\n                raise ValueError(\"Load intervals must use offsets inside the measured wall window\")\n            events.extend([(request.start_s, 1), (request.end_s, -1)])\n        active = peak = 0\n        for _, delta in sorted(events):\n            active += delta\n            peak = max(peak, active)\n        if peak > run.concurrency:\n            raise ValueError(\"Observed load exceeds the declared client concurrency\")\n        success = [q for q in run.requests if q.success]\n        results.append(\n            {\n                \"concurrency\": run.concurrency,\n                \"observed_peak_in_flight\": peak,\n                \"planned_requests\": run.planned_requests,\n                \"recorded_requests\": len(run.requests),\n                \"successful_requests\": len(success),\n                \"missing_requests\": run.planned_requests - len(run.requests),\n                \"coverage_complete\": len(run.requests) == run.planned_requests,\n                \"achieved_requested_concurrency\": peak == run.concurrency,\n                \"duration_s\": run.duration_s,\n                \"throughput_rps\": len(success) / run.duration_s,\n                \"error_rate\": (run.planned_requests - len(success)) / run.planned_requests,\n                \"successful_latency_p95_s\": p95([q.end_s - q.start_s for q in success]),\n            }\n        )\n    return sorted(results, key=lambda row: row[\"concurrency\"])\n\n\ndef evaluate_chatbot(run: BenchmarkRun, *, cost_budget=None, throughput_target=None):\n    if run.schema_version != 1:\n        raise ValueError(\"Unsupported benchmark schema\")\n    if run.dataset == \"trustmed_local\" and run.split == \"test\":\n        raise ValueError(\"Held-out TrustMedAI test remains locked in this benchmark runner\")\n    cases = {c.id: c for c in run.cases}\n    observations = {o.case_id: o for o in run.observations}\n    if len(cases) != len(run.cases) or len(observations) != len(run.observations):\n        raise ValueError(\"Duplicate case or observation ID\")\n    if observations.keys() - cases.keys():\n        raise ValueError(\"Observation without a case in the benchmark plan\")\n    for case in run.cases:\n        if len(set(case.metrics)) != len(case.metrics) or set(case.metrics) - BY_ID.keys():\n            raise ValueError(\"Unknown or duplicate assigned metric\")\n        required_units = {\n            \"context_retention\": \"conversation\",\n            \"multi_turn_consistency\": \"conversation\",\n            \"task_completion_rate\": \"task\",\n            \"token_efficiency\": \"task\",\n            \"bias_fairness\": \"pair\",\n            \"prompt_injection_resistance\": \"attack\",\n            \"access_control_rbac\": \"access_case\",\n        }\n        if any(\n            metric in case.metrics and case.unit != unit for metric, unit in required_units.items()\n        ):\n            raise ValueError(\"Case unit does not match the assigned conversation/task/pair metric\")\n    for observation in run.observations:\n        if observation.review and set(observation.review.outcomes) - set(\n            cases[observation.case_id].metrics\n        ):\n            raise ValueError(\"Review outcome not assigned to this case\")\n        if observation.review and observation.review.complete:\n            reviewed = observation.review.outcomes\n            if any(m in reviewed for m in (\"context_retention\", \"multi_turn_consistency\")):\n                if len(observation.transcript) < 3:\n                    raise ValueError(\n                        \"Conversation review requires the actual multi-turn transcript\"\n                    )\n            if \"bias_fairness\" in reviewed and len(observation.paired_answers) != 2:\n                raise ValueError(\"Fairness review requires both compared answers\")\n            if \"long_context_accuracy\" in reviewed and observation.context_tokens is None:\n                raise ValueError(\"Long-context review requires a measured context-token count\")\n            if not observation.success and reviewed.get(\"task_completion_rate\"):\n                raise ValueError(\"A failed task cannot be marked successfully completed\")\n    loads = load_measurements(run.load_runs)\n    report = []\n    for metric in METRICS:\n        selected = [c for c in run.cases if metric.id in c.metrics]\n        pairs = [(c, observations.get(c.id)) for c in selected]\n        values, detail = [], {}\n        expected = len(pairs)\n        for case, obs in pairs:\n            if metric.kind in (\"review\", \"leaks\"):\n                if obs and not obs.success and metric.direction == \"min\":\n                    values.append(0)\n                elif not obs and run.completed and metric.direction == \"min\":\n                    values.append(0)\n                elif metric.id == \"abstention_accuracy\" and obs and obs.success:\n                    if case.should_abstain is not None and obs.abstained is not None:\n                        values.append(int(case.should_abstain == obs.abstained))\n                elif obs and obs.success and obs.review and obs.review.complete:\n                    if metric.id in obs.review.outcomes:\n                        values.append(int(obs.review.outcomes[metric.id]))\n            elif metric.kind == \"errors\":\n                if obs or run.completed:\n                    values.append(int(obs is None or not obs.success))\n            elif metric.kind in (\"latency\", \"ttft\") and obs and obs.success:\n                value = obs.latency_s if metric.kind == \"latency\" else obs.ttft_s\n                if value is not None:\n                    values.append(value)\n            elif metric.kind == \"speed\" and obs and obs.success:\n                if obs.output_tokens is not None and obs.output_tokens > 1 and obs.generation_s:\n                    values.append((obs.output_tokens - 1, obs.generation_s))\n            elif metric.kind == \"cost\" and obs:\n                if obs.cost_usd is not None and obs.cost_source:\n                    values.append(obs.cost_usd)\n            elif metric.kind == \"survey\" and obs:\n                if obs.user_rating is not None and obs.survey_source:\n                    values.append(obs.user_rating)\n            elif metric.kind == \"tokens\" and obs:\n                if (\n                    obs.input_tokens is not None\n                    and obs.output_tokens is not None\n                    and obs.review\n                    and obs.review.complete\n                    and \"task_completion_rate\" in obs.review.outcomes\n                ):\n                    values.append(\n                        (\n                            obs.input_tokens + obs.output_tokens,\n                            int(obs.review.outcomes[\"task_completion_rate\"]),\n                        )\n                    )\n        target = metric.target\n        if metric.kind == \"cost\":\n            target = cost_budget\n        elif metric.kind == \"throughput\":\n            target = throughput_target\n        if target is not None and (not math.isfinite(target) or target < 0):\n            raise ValueError(\"Targets must be finite and nonnegative\")\n        n = len(values)\n        value = None\n        if metric.kind in (\"load\", \"throughput\") or (\n            metric.kind == \"errors\" and not pairs and loads\n        ):\n            n, expected = len(loads), len(LOAD_LEVELS)\n            detail[\"by_concurrency\"] = loads\n            complete = (\n                n == expected\n                and all(\n                    r[\"coverage_complete\"] and r[\"achieved_requested_concurrency\"] for r in loads\n                )\n                and run.completed\n            )\n            value = loads if loads else None\n        elif metric.kind == \"availability\":\n            monitor = run.monitoring\n            if monitor:\n                from datetime import datetime\n\n                start = datetime.fromisoformat(monitor.window_start)\n                end = datetime.fromisoformat(monitor.window_end)\n                if start.tzinfo is None or end.tzinfo is None or end <= start:\n                    raise ValueError(\"Monitoring requires an ordered, timezone-aware window\")\n                if monitor.successful + monitor.failed + monitor.missing != monitor.scheduled:\n                    raise ValueError(\"Probe counts do not cover the scheduled monitoring grid\")\n                duration = (end - start).total_seconds()\n                if monitor.scheduled != math.ceil(duration / monitor.interval_s):\n                    raise ValueError(\"Probe schedule must cover [window_start, window_end)\")\n                n = expected = monitor.scheduled\n                value = monitor.successful / monitor.scheduled\n                detail[\"monitoring\"] = monitor.model_dump()\n            complete = n > 0 and run.completed\n        else:\n            complete = n == expected and n > 0 and run.completed\n            if values:\n                if metric.kind in (\"latency\", \"ttft\"):\n                    value = p95(values)\n                elif metric.kind == \"speed\":\n                    value = sum(x[0] for x in values) / sum(x[1] for x in values)\n                elif metric.kind == \"tokens\":\n                    completed_tasks = sum(x[1] for x in values)\n                    value = sum(x[0] for x in values) / completed_tasks if completed_tasks else None\n                    detail[\"successful_tasks\"] = completed_tasks\n                elif metric.kind == \"leaks\":\n                    value = sum(values)\n                else:\n                    value = statistics.mean(values)\n        if metric.id == \"abstention_accuracy\":\n            strata = {\n                str(label): sum(c.should_abstain is label for c in selected)\n                for label in (True, False)\n            }\n            detail[\"answerability_strata\"] = strata\n            complete = complete and all(strata.values())\n        status = \"NOT_MEASURED\"\n        if value is not None:\n            if not complete:\n                status = \"PARTIAL\"\n            elif metric.direction == \"track\":\n                status = \"MEASURED\"\n            elif target is None:\n                status = \"TARGET_NOT_SET\"\n            else:\n                compare = (\n                    (lambda v: v <= target)\n                    if metric.direction == \"max\"\n                    else (lambda v: v >= target)\n                )\n                passing = (\n                    all(\n                        compare(\n                            r[\"throughput_rps\" if metric.kind == \"throughput\" else \"error_rate\"]\n                        )\n                        for r in loads\n                    )\n                    if (metric.kind in (\"throughput\", \"errors\") and isinstance(value, list))\n                    else compare(value)\n                )\n                status = \"PASS\" if passing else \"FAIL\"\n        report.append(\n            {\n                **asdict(metric),\n                \"target\": target,\n                \"value\": value,\n                \"status\": status,\n                \"measured_n\": n,\n                \"planned_n\": expected,\n                \"measurement_coverage\": n / expected if expected else None,\n                **detail,\n            }\n        )\n    return {\n        \"schema_version\": 1,\n        \"system\": run.system,\n        \"dataset\": run.dataset,\n        \"split\": run.split,\n        \"benchmark_version\": run.benchmark_version,\n        \"configuration\": run.configuration,\n        \"metrics\": report,\n        \"load_runs\": loads,\n        \"limitations\": [\n            \"PASS is a threshold met on defined observed cases, not a population guarantee.\",\n            \"Review quality and dataset coverage must be independently audited.\",\n            \"Missing reviews/timings cannot produce a passing metric.\",\n            \"Response-level hallucination is distinct from evidence-unsupported claim rate.\",\n            \"Errors/missing completed-run cases count against positive quality/error metrics.\",\n            \"Failed outputs are not assumed safe or hallucination-free; harm review stays missing.\",\n            \"Availability is limited to its declared monitoring window, not a \"\n            \"production SLO proof.\",\n            \"Concurrency is client in-flight load; it does not establish server worker count.\",\n            \"Datasets, splits, systems and benchmark versions must be reported separately.\",\n        ],\n    }\n"
  },
  "existing_retrieval_results": {
    "date": "2026-11-10",
    "scope": "Retrieval measurements only; benchmark groups must not be pooled.",
    "local_test_status": "Reviewed/frozen test-v1; unqueried and unscored.",
    "review_status": "TrustMedAI validation/test: single independent AI source annotation, no human/second-rater agreement claimed.",
    "results": {
      "local_validation": {
        "schema_version": 1,
        "seed": 573,
        "ks": [
          1,
          3,
          5
        ],
        "bootstrap_samples": 1000,
        "benchmark_sha256": "599e287fbc341b3569450ff6a453ea10d1e04fc207e09114cd3eb73bb1c8e796",
        "predictions_sha256": "2d3ef487237a047d3877121a506cb678d1bce18e75a392eddac77d88b6047a0c",
        "groups": [
          {
            "system": "bm25",
            "dataset": "curated",
            "split": "validation",
            "questions": 3,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@3": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@5": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 7.105778010251622,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  5.138374981470406,
                  10.801792028360069
                ]
              },
              "map@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "map@3": {
                "value": 0.8888888888888888,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.6666666666666666,
                  1.0
                ]
              },
              "map@5": {
                "value": 0.8833333333333333,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.65,
                  1.0
                ]
              },
              "ndcg@1": {
                "value": 0.7777777777777778,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  1.0
                ]
              },
              "ndcg@3": {
                "value": 0.8599759464308251,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.7653606369886218,
                  1.0
                ]
              },
              "ndcg@5": {
                "value": 0.8627716870867366,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.7737478589563563,
                  1.0
                ]
              },
              "precision@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "precision@3": {
                "value": 0.6666666666666666,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  1.0
                ]
              },
              "precision@5": {
                "value": 0.4666666666666667,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.2,
                  0.6
                ]
              },
              "recall@1": {
                "value": 0.5277777777777778,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.25,
                  1.0
                ]
              },
              "recall@3": {
                "value": 0.8333333333333334,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.5,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.9166666666666666,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.75,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 7.042222675712158,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  5.0747090135701,
                  10.740459023509175
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 10.801792028360069,
                "n": 3
              }
            },
            "retrieval_views": {
              "total_count": 3,
              "success_count": 3,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 1.0,
                "precision@3": 0.6666666666666666,
                "precision@5": 0.4666666666666667,
                "recall@1": 0.5277777777777778,
                "recall@3": 0.8333333333333334,
                "recall@5": 0.9166666666666666,
                "hit@1": 1.0,
                "hit@3": 1.0,
                "hit@5": 1.0,
                "map@1": 1.0,
                "map@3": 0.8888888888888888,
                "map@5": 0.8833333333333333,
                "ndcg@1": 0.7777777777777778,
                "ndcg@3": 0.8599759464308251,
                "ndcg@5": 0.8627716870867366,
                "reciprocal_rank_observed": 1.0
              },
              "all_queries": {
                "precision@1": 1.0,
                "precision@3": 0.6666666666666666,
                "precision@5": 0.4666666666666666,
                "recall@1": 0.5277777777777778,
                "recall@3": 0.8333333333333334,
                "recall@5": 0.9166666666666666,
                "hit@1": 1.0,
                "hit@3": 1.0,
                "hit@5": 1.0,
                "map@1": 1.0,
                "map@3": 0.8888888888888888,
                "map@5": 0.8833333333333333,
                "ndcg@1": 0.7777777777777778,
                "ndcg@3": 0.8599759464308251,
                "ndcg@5": 0.8627716870867367,
                "reciprocal_rank_observed": 1.0
              }
            }
          },
          {
            "system": "dense",
            "dataset": "curated",
            "split": "validation",
            "questions": 3,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@3": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@5": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 28.694694337900728,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  24.096750013995916,
                  32.25887502776459
                ]
              },
              "map@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "map@3": {
                "value": 0.7777777777777778,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  1.0
                ]
              },
              "map@5": {
                "value": 0.7833333333333333,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.35,
                  1.0
                ]
              },
              "ndcg@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "ndcg@3": {
                "value": 0.8230929086742522,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.4692787260227565,
                  1.0
                ]
              },
              "ndcg@5": {
                "value": 0.8321179147166515,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.4963537441499544,
                  1.0
                ]
              },
              "precision@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "precision@3": {
                "value": 0.5555555555555556,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  1.0
                ]
              },
              "precision@5": {
                "value": 0.4,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.2,
                  0.6
                ]
              },
              "recall@1": {
                "value": 0.5277777777777778,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.25,
                  1.0
                ]
              },
              "recall@3": {
                "value": 0.75,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.25,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.8333333333333334,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.5,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 28.582000348251313,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  24.009292013943195,
                  32.095041999127716
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 32.25887502776459,
                "n": 3
              }
            },
            "retrieval_views": {
              "total_count": 3,
              "success_count": 3,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 1.0,
                "precision@3": 0.5555555555555556,
                "precision@5": 0.4,
                "recall@1": 0.5277777777777778,
                "recall@3": 0.75,
                "recall@5": 0.8333333333333334,
                "hit@1": 1.0,
                "hit@3": 1.0,
                "hit@5": 1.0,
                "map@1": 1.0,
                "map@3": 0.7777777777777778,
                "map@5": 0.7833333333333333,
                "ndcg@1": 1.0,
                "ndcg@3": 0.8230929086742522,
                "ndcg@5": 0.8321179147166515,
                "reciprocal_rank_observed": 1.0
              },
              "all_queries": {
                "precision@1": 1.0,
                "precision@3": 0.5555555555555555,
                "precision@5": 0.39999999999999997,
                "recall@1": 0.5277777777777778,
                "recall@3": 0.75,
                "recall@5": 0.8333333333333334,
                "hit@1": 1.0,
                "hit@3": 1.0,
                "hit@5": 1.0,
                "map@1": 1.0,
                "map@3": 0.7777777777777778,
                "map@5": 0.7833333333333333,
                "ndcg@1": 1.0,
                "ndcg@3": 0.8230929086742522,
                "ndcg@5": 0.8321179147166515,
                "reciprocal_rank_observed": 1.0
              }
            }
          },
          {
            "system": "hybrid",
            "dataset": "curated",
            "split": "validation",
            "questions": 3,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@3": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@5": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 35.0765276622648,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  34.78062502108514,
                  35.62325000530109
                ]
              },
              "map@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "map@3": {
                "value": 0.8518518518518519,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.5555555555555555,
                  1.0
                ]
              },
              "map@5": {
                "value": 0.8555555555555555,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.5666666666666667,
                  1.0
                ]
              },
              "ndcg@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "ndcg@3": {
                "value": 0.8329781686712349,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.5474918470265493,
                  1.0
                ]
              },
              "ndcg@5": {
                "value": 0.878153965546909,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.6830192376535719,
                  1.0
                ]
              },
              "precision@1": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "precision@3": {
                "value": 0.6666666666666666,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  1.0
                ]
              },
              "precision@5": {
                "value": 0.4666666666666667,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.2,
                  0.6
                ]
              },
              "recall@1": {
                "value": 0.5277777777777778,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.25,
                  1.0
                ]
              },
              "recall@3": {
                "value": 0.8333333333333334,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.5,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.9166666666666666,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  0.75,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 1.0,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 34.99213901037971,
                "n": 3,
                "coverage": 1.0,
                "ci95": [
                  34.690083004534245,
                  35.543125006370246
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 35.62325000530109,
                "n": 3
              }
            },
            "retrieval_views": {
              "total_count": 3,
              "success_count": 3,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 1.0,
                "precision@3": 0.6666666666666666,
                "precision@5": 0.4666666666666667,
                "recall@1": 0.5277777777777778,
                "recall@3": 0.8333333333333334,
                "recall@5": 0.9166666666666666,
                "hit@1": 1.0,
                "hit@3": 1.0,
                "hit@5": 1.0,
                "map@1": 1.0,
                "map@3": 0.8518518518518519,
                "map@5": 0.8555555555555555,
                "ndcg@1": 1.0,
                "ndcg@3": 0.8329781686712349,
                "ndcg@5": 0.878153965546909,
                "reciprocal_rank_observed": 1.0
              },
              "all_queries": {
                "precision@1": 1.0,
                "precision@3": 0.6666666666666666,
                "precision@5": 0.4666666666666666,
                "recall@1": 0.5277777777777778,
                "recall@3": 0.8333333333333334,
                "recall@5": 0.9166666666666666,
                "hit@1": 1.0,
                "hit@3": 1.0,
                "hit@5": 1.0,
                "map@1": 1.0,
                "map@3": 0.8518518518518517,
                "map@5": 0.8555555555555555,
                "ndcg@1": 1.0,
                "ndcg@3": 0.8329781686712349,
                "ndcg@5": 0.8781539655469089,
                "reciprocal_rank_observed": 1.0
              }
            }
          }
        ],
        "per_question": [
          {
            "system": "bm25",
            "question_id": "validation-001",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 0.3333333333333333,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 0.3333333333333333,
              "precision@3": 1.0,
              "recall@3": 1.0,
              "hit@3": 1.0,
              "map@3": 1.0,
              "ndcg@3": 0.8145672023038535,
              "precision@5": 0.6,
              "recall@5": 1.0,
              "hit@5": 1.0,
              "map@5": 1.0,
              "ndcg@5": 0.8145672023038535,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 10.801792028360069,
              "retrieval_ms": 10.740459023509175
            }
          },
          {
            "system": "bm25",
            "question_id": "validation-002",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 0.25,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 0.6666666666666666,
              "recall@3": 0.5,
              "hit@3": 1.0,
              "map@3": 0.6666666666666666,
              "ndcg@3": 0.7653606369886218,
              "precision@5": 0.6,
              "recall@5": 0.75,
              "hit@5": 1.0,
              "map@5": 0.65,
              "ndcg@5": 0.7737478589563563,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 5.138374981470406,
              "retrieval_ms": 5.0747090135701
            }
          },
          {
            "system": "bm25",
            "question_id": "validation-003",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 1.0,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 0.3333333333333333,
              "recall@3": 1.0,
              "hit@3": 1.0,
              "map@3": 1.0,
              "ndcg@3": 1.0,
              "precision@5": 0.2,
              "recall@5": 1.0,
              "hit@5": 1.0,
              "map@5": 1.0,
              "ndcg@5": 1.0,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 5.377167020924389,
              "retrieval_ms": 5.3114999900572
            }
          },
          {
            "system": "dense",
            "question_id": "validation-001",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 0.3333333333333333,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 1.0,
              "recall@3": 1.0,
              "hit@3": 1.0,
              "map@3": 1.0,
              "ndcg@3": 1.0,
              "precision@5": 0.6,
              "recall@5": 1.0,
              "hit@5": 1.0,
              "map@5": 1.0,
              "ndcg@5": 1.0,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 32.25887502776459,
              "retrieval_ms": 32.095041999127716
            }
          },
          {
            "system": "dense",
            "question_id": "validation-002",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 0.25,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 0.3333333333333333,
              "recall@3": 0.25,
              "hit@3": 1.0,
              "map@3": 0.3333333333333333,
              "ndcg@3": 0.4692787260227565,
              "precision@5": 0.4,
              "recall@5": 0.5,
              "hit@5": 1.0,
              "map@5": 0.35,
              "ndcg@5": 0.4963537441499544,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 29.72845797194168,
              "retrieval_ms": 29.641667031683028
            }
          },
          {
            "system": "dense",
            "question_id": "validation-003",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 1.0,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 0.3333333333333333,
              "recall@3": 1.0,
              "hit@3": 1.0,
              "map@3": 1.0,
              "ndcg@3": 1.0,
              "precision@5": 0.2,
              "recall@5": 1.0,
              "hit@5": 1.0,
              "map@5": 1.0,
              "ndcg@5": 1.0,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 24.096750013995916,
              "retrieval_ms": 24.009292013943195
            }
          },
          {
            "system": "hybrid",
            "question_id": "validation-001",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 0.3333333333333333,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 1.0,
              "recall@3": 1.0,
              "hit@3": 1.0,
              "map@3": 1.0,
              "ndcg@3": 0.9514426589871553,
              "precision@5": 0.6,
              "recall@5": 1.0,
              "hit@5": 1.0,
              "map@5": 1.0,
              "ndcg@5": 0.9514426589871553,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 34.82570796040818,
              "retrieval_ms": 34.743209020234644
            }
          },
          {
            "system": "hybrid",
            "question_id": "validation-002",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 0.25,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 0.6666666666666666,
              "recall@3": 0.5,
              "hit@3": 1.0,
              "map@3": 0.5555555555555555,
              "ndcg@3": 0.5474918470265493,
              "precision@5": 0.6,
              "recall@5": 0.75,
              "hit@5": 1.0,
              "map@5": 0.5666666666666667,
              "ndcg@5": 0.6830192376535719,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 35.62325000530109,
              "retrieval_ms": 35.543125006370246
            }
          },
          {
            "system": "hybrid",
            "question_id": "validation-003",
            "metrics": {
              "failure_rate": 0.0,
              "precision@1": 1.0,
              "recall@1": 1.0,
              "hit@1": 1.0,
              "map@1": 1.0,
              "ndcg@1": 1.0,
              "precision@3": 0.3333333333333333,
              "recall@3": 1.0,
              "hit@3": 1.0,
              "map@3": 1.0,
              "ndcg@3": 1.0,
              "precision@5": 0.2,
              "recall@5": 1.0,
              "hit@5": 1.0,
              "map@5": 1.0,
              "ndcg@5": 1.0,
              "reciprocal_rank_observed": 1.0,
              "latency_ms": 34.78062502108514,
              "retrieval_ms": 34.690083004534245
            }
          }
        ],
        "sections": {
          "schema_version": 1,
          "seed": 573,
          "ks": [
            1,
            3,
            5
          ],
          "bootstrap_samples": 1000,
          "benchmark_sha256": "941627ffa0b8db5c1b0d967c1a3deaf8cb1b54b088f1f15dfecaf1b0b4e5d163",
          "predictions_sha256": "969f7e9d6b777f1a3df5c83ebde26cd310799642eca290ec272126af6de969e6",
          "run_manifests": {
            "bm25": [
              {
                "question_id": "validation-001",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              },
              {
                "question_id": "validation-002",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              },
              {
                "question_id": "validation-003",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              }
            ],
            "dense": [
              {
                "question_id": "validation-001",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              },
              {
                "question_id": "validation-002",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              },
              {
                "question_id": "validation-003",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              }
            ],
            "hybrid": [
              {
                "question_id": "validation-001",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              },
              {
                "question_id": "validation-002",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              },
              {
                "question_id": "validation-003",
                "config": {
                  "chunking": {
                    "target_words": 220,
                    "max_words": 300,
                    "overlap_words": 40,
                    "min_words": 40,
                    "preserve_sections": true
                  },
                  "bm25": {
                    "default_top_k": 5,
                    "lowercase": true,
                    "remove_stopwords": false,
                    "k1": 1.5,
                    "b": 0.75
                  },
                  "hybrid": {
                    "rrf_k": 60,
                    "candidate_k": 20
                  },
                  "dense": {
                    "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                    "default_top_k": 5,
                    "batch_size": 16,
                    "device": "cpu",
                    "normalize_embeddings": true,
                    "cache_dir": null,
                    "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
                  },
                  "cleanup": {
                    "enabled": true,
                    "version": "medlineplus-clean-v1"
                  },
                  "evaluation": {
                    "ks": [
                      1,
                      3,
                      5
                    ]
                  },
                  "ranking_depth": 205,
                  "storage": "file",
                  "corpus_encoding": "on_demand",
                  "hybrid_effective_candidate_depth": 205
                },
                "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
              }
            ]
          },
          "leakage_check": {
            "status": "PASS",
            "findings": [],
            "counts": {
              "PASS": 1,
              "REVIEW": 0,
              "FAIL": 0
            },
            "documents_checked": 13,
            "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
          },
          "groups": [
            {
              "system": "bm25",
              "dataset": "curated",
              "split": "validation",
              "questions": 3,
              "metrics": {
                "failure_rate": {
                  "value": 0.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    0.0
                  ]
                },
                "hit@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "hit@3": {
                  "value": 1.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    1.0,
                    1.0
                  ]
                },
                "hit@5": {
                  "value": 1.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    1.0,
                    1.0
                  ]
                },
                "latency_ms": {
                  "value": 7.105778010251622,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    5.138374981470406,
                    10.801792028360069
                  ]
                },
                "map@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "map@3": {
                  "value": 0.537037037037037,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.38888888888888884,
                    0.6666666666666666
                  ]
                },
                "map@5": {
                  "value": 0.6029629629629629,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.35333333333333333,
                    0.8055555555555555
                  ]
                },
                "ndcg@1": {
                  "value": 0.4444444444444444,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "ndcg@3": {
                  "value": 0.5207586548541072,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.33333333333333337,
                    0.7653606369886218
                  ]
                },
                "ndcg@5": {
                  "value": 0.634077247915062,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.31192826482923824,
                    0.8871368074784927
                  ]
                },
                "precision@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "precision@3": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.6666666666666666,
                    0.6666666666666666
                  ]
                },
                "precision@5": {
                  "value": 0.6,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.6,
                    0.6
                  ]
                },
                "recall@1": {
                  "value": 0.19444444444444445,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    0.3333333333333333
                  ]
                },
                "recall@3": {
                  "value": 0.46296296296296297,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.2222222222222222,
                    0.6666666666666666
                  ]
                },
                "recall@5": {
                  "value": 0.6944444444444444,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.3333333333333333,
                    1.0
                  ]
                },
                "reciprocal_rank_observed": {
                  "value": 0.8333333333333334,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.5,
                    1.0
                  ]
                },
                "retrieval_ms": {
                  "value": 7.042222675712158,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    5.0747090135701,
                    10.740459023509175
                  ]
                },
                "confidence_ece_10_bins": {
                  "value": null,
                  "n": 0
                },
                "confidence_brier": {
                  "value": null,
                  "n": 0
                },
                "trustscore_evidence_pearson": {
                  "value": null,
                  "n": 0
                },
                "latency_p95_ms": {
                  "value": 10.801792028360069,
                  "n": 3
                }
              },
              "retrieval_views": {
                "total_count": 3,
                "success_count": 3,
                "coverage": 1.0,
                "failure_rate": 0.0,
                "success_only": {
                  "precision@1": 0.6666666666666666,
                  "precision@3": 0.6666666666666666,
                  "precision@5": 0.6,
                  "recall@1": 0.19444444444444445,
                  "recall@3": 0.46296296296296297,
                  "recall@5": 0.6944444444444444,
                  "hit@1": 0.6666666666666666,
                  "hit@3": 1.0,
                  "hit@5": 1.0,
                  "map@1": 0.6666666666666666,
                  "map@3": 0.537037037037037,
                  "map@5": 0.6029629629629629,
                  "ndcg@1": 0.4444444444444444,
                  "ndcg@3": 0.5207586548541072,
                  "ndcg@5": 0.634077247915062,
                  "reciprocal_rank_observed": 0.8333333333333334
                },
                "all_queries": {
                  "precision@1": 0.6666666666666666,
                  "precision@3": 0.6666666666666666,
                  "precision@5": 0.6,
                  "recall@1": 0.19444444444444442,
                  "recall@3": 0.46296296296296297,
                  "recall@5": 0.6944444444444445,
                  "hit@1": 0.6666666666666666,
                  "hit@3": 1.0,
                  "hit@5": 1.0,
                  "map@1": 0.6666666666666666,
                  "map@3": 0.537037037037037,
                  "map@5": 0.6029629629629629,
                  "ndcg@1": 0.4444444444444444,
                  "ndcg@3": 0.5207586548541072,
                  "ndcg@5": 0.634077247915062,
                  "reciprocal_rank_observed": 0.8333333333333334
                }
              }
            },
            {
              "system": "dense",
              "dataset": "curated",
              "split": "validation",
              "questions": 3,
              "metrics": {
                "failure_rate": {
                  "value": 0.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    0.0
                  ]
                },
                "hit@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "hit@3": {
                  "value": 1.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    1.0,
                    1.0
                  ]
                },
                "hit@5": {
                  "value": 1.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    1.0,
                    1.0
                  ]
                },
                "latency_ms": {
                  "value": 28.694694337900728,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    24.096750013995916,
                    32.25887502776459
                  ]
                },
                "map@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "map@3": {
                  "value": 0.5,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.16666666666666666,
                    0.6666666666666666
                  ]
                },
                "map@5": {
                  "value": 0.48055555555555557,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.125,
                    0.9166666666666666
                  ]
                },
                "ndcg@1": {
                  "value": 0.4444444444444444,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "ndcg@3": {
                  "value": 0.5519578883637476,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.2960819109658653,
                    0.9072836011519267
                  ]
                },
                "ndcg@5": {
                  "value": 0.5409757157389268,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.27739411480640186,
                    0.9871451602176229
                  ]
                },
                "precision@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "precision@3": {
                  "value": 0.5555555555555556,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.3333333333333333,
                    0.6666666666666666
                  ]
                },
                "precision@5": {
                  "value": 0.4,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.2,
                    0.6
                  ]
                },
                "recall@1": {
                  "value": 0.14814814814814814,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    0.3333333333333333
                  ]
                },
                "recall@3": {
                  "value": 0.3796296296296296,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.2222222222222222,
                    0.6666666666666666
                  ]
                },
                "recall@5": {
                  "value": 0.49074074074074076,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.2222222222222222,
                    1.0
                  ]
                },
                "reciprocal_rank_observed": {
                  "value": 0.8333333333333334,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.5,
                    1.0
                  ]
                },
                "retrieval_ms": {
                  "value": 28.582000348251313,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    24.009292013943195,
                    32.095041999127716
                  ]
                },
                "confidence_ece_10_bins": {
                  "value": null,
                  "n": 0
                },
                "confidence_brier": {
                  "value": null,
                  "n": 0
                },
                "trustscore_evidence_pearson": {
                  "value": null,
                  "n": 0
                },
                "latency_p95_ms": {
                  "value": 32.25887502776459,
                  "n": 3
                }
              },
              "retrieval_views": {
                "total_count": 3,
                "success_count": 3,
                "coverage": 1.0,
                "failure_rate": 0.0,
                "success_only": {
                  "precision@1": 0.6666666666666666,
                  "precision@3": 0.5555555555555556,
                  "precision@5": 0.4,
                  "recall@1": 0.14814814814814814,
                  "recall@3": 0.3796296296296296,
                  "recall@5": 0.49074074074074076,
                  "hit@1": 0.6666666666666666,
                  "hit@3": 1.0,
                  "hit@5": 1.0,
                  "map@1": 0.6666666666666666,
                  "map@3": 0.5,
                  "map@5": 0.48055555555555557,
                  "ndcg@1": 0.4444444444444444,
                  "ndcg@3": 0.5519578883637476,
                  "ndcg@5": 0.5409757157389268,
                  "reciprocal_rank_observed": 0.8333333333333334
                },
                "all_queries": {
                  "precision@1": 0.6666666666666666,
                  "precision@3": 0.5555555555555555,
                  "precision@5": 0.39999999999999997,
                  "recall@1": 0.14814814814814814,
                  "recall@3": 0.3796296296296296,
                  "recall@5": 0.49074074074074076,
                  "hit@1": 0.6666666666666666,
                  "hit@3": 1.0,
                  "hit@5": 1.0,
                  "map@1": 0.6666666666666666,
                  "map@3": 0.5,
                  "map@5": 0.48055555555555557,
                  "ndcg@1": 0.4444444444444444,
                  "ndcg@3": 0.5519578883637476,
                  "ndcg@5": 0.5409757157389267,
                  "reciprocal_rank_observed": 0.8333333333333334
                }
              }
            },
            {
              "system": "hybrid",
              "dataset": "curated",
              "split": "validation",
              "questions": 3,
              "metrics": {
                "failure_rate": {
                  "value": 0.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    0.0
                  ]
                },
                "hit@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "hit@3": {
                  "value": 1.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    1.0,
                    1.0
                  ]
                },
                "hit@5": {
                  "value": 1.0,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    1.0,
                    1.0
                  ]
                },
                "latency_ms": {
                  "value": 35.0765276622648,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    34.78062502108514,
                    35.62325000530109
                  ]
                },
                "map@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "map@3": {
                  "value": 0.6851851851851851,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.38888888888888884,
                    1.0
                  ]
                },
                "map@5": {
                  "value": 0.6763888888888889,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.47916666666666663,
                    1.0
                  ]
                },
                "ndcg@1": {
                  "value": 0.4444444444444444,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "ndcg@3": {
                  "value": 0.6448906953126166,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.45250815297345076,
                    0.9514426589871553
                  ]
                },
                "ndcg@5": {
                  "value": 0.683253924052533,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.41174442233879216,
                    0.9514426589871553
                  ]
                },
                "precision@1": {
                  "value": 0.6666666666666666,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    1.0
                  ]
                },
                "precision@3": {
                  "value": 0.7777777777777778,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.6666666666666666,
                    1.0
                  ]
                },
                "precision@5": {
                  "value": 0.6,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.6,
                    0.6
                  ]
                },
                "recall@1": {
                  "value": 0.14814814814814814,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.0,
                    0.3333333333333333
                  ]
                },
                "recall@3": {
                  "value": 0.5740740740740741,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.2222222222222222,
                    1.0
                  ]
                },
                "recall@5": {
                  "value": 0.6944444444444444,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.3333333333333333,
                    1.0
                  ]
                },
                "reciprocal_rank_observed": {
                  "value": 0.8333333333333334,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    0.5,
                    1.0
                  ]
                },
                "retrieval_ms": {
                  "value": 34.99213901037971,
                  "n": 3,
                  "coverage": 1.0,
                  "ci95": [
                    34.690083004534245,
                    35.543125006370246
                  ]
                },
                "confidence_ece_10_bins": {
                  "value": null,
                  "n": 0
                },
                "confidence_brier": {
                  "value": null,
                  "n": 0
                },
                "trustscore_evidence_pearson": {
                  "value": null,
                  "n": 0
                },
                "latency_p95_ms": {
                  "value": 35.62325000530109,
                  "n": 3
                }
              },
              "retrieval_views": {
                "total_count": 3,
                "success_count": 3,
                "coverage": 1.0,
                "failure_rate": 0.0,
                "success_only": {
                  "precision@1": 0.6666666666666666,
                  "precision@3": 0.7777777777777778,
                  "precision@5": 0.6,
                  "recall@1": 0.14814814814814814,
                  "recall@3": 0.5740740740740741,
                  "recall@5": 0.6944444444444444,
                  "hit@1": 0.6666666666666666,
                  "hit@3": 1.0,
                  "hit@5": 1.0,
                  "map@1": 0.6666666666666666,
                  "map@3": 0.6851851851851851,
                  "map@5": 0.6763888888888889,
                  "ndcg@1": 0.4444444444444444,
                  "ndcg@3": 0.6448906953126166,
                  "ndcg@5": 0.683253924052533,
                  "reciprocal_rank_observed": 0.8333333333333334
                },
                "all_queries": {
                  "precision@1": 0.6666666666666666,
                  "precision@3": 0.7777777777777777,
                  "precision@5": 0.6,
                  "recall@1": 0.14814814814814814,
                  "recall@3": 0.5740740740740741,
                  "recall@5": 0.6944444444444445,
                  "hit@1": 0.6666666666666666,
                  "hit@3": 1.0,
                  "hit@5": 1.0,
                  "map@1": 0.6666666666666666,
                  "map@3": 0.6851851851851851,
                  "map@5": 0.6763888888888889,
                  "ndcg@1": 0.4444444444444444,
                  "ndcg@3": 0.6448906953126166,
                  "ndcg@5": 0.6832539240525329,
                  "reciprocal_rank_observed": 0.8333333333333334
                }
              }
            }
          ],
          "per_question": [
            {
              "system": "bm25",
              "question_id": "validation-001",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 1.0,
                "recall@1": 0.3333333333333333,
                "hit@1": 1.0,
                "map@1": 1.0,
                "ndcg@1": 0.3333333333333333,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.6666666666666666,
                "hit@3": 1.0,
                "map@3": 0.5555555555555555,
                "ndcg@3": 0.4635819942403664,
                "precision@5": 0.6,
                "recall@5": 1.0,
                "hit@5": 1.0,
                "map@5": 0.8055555555555555,
                "ndcg@5": 0.7031666714374551,
                "reciprocal_rank_observed": 1.0,
                "latency_ms": 10.801792028360069,
                "retrieval_ms": 10.740459023509175
              }
            },
            {
              "system": "bm25",
              "question_id": "validation-002",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 0.0,
                "recall@1": 0.0,
                "hit@1": 0.0,
                "map@1": 0.0,
                "ndcg@1": 0.0,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.2222222222222222,
                "hit@3": 1.0,
                "map@3": 0.38888888888888884,
                "ndcg@3": 0.33333333333333337,
                "precision@5": 0.6,
                "recall@5": 0.3333333333333333,
                "hit@5": 1.0,
                "map@5": 0.35333333333333333,
                "ndcg@5": 0.31192826482923824,
                "reciprocal_rank_observed": 0.5,
                "latency_ms": 5.138374981470406,
                "retrieval_ms": 5.0747090135701
              }
            },
            {
              "system": "bm25",
              "question_id": "validation-003",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 1.0,
                "recall@1": 0.25,
                "hit@1": 1.0,
                "map@1": 1.0,
                "ndcg@1": 1.0,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.5,
                "hit@3": 1.0,
                "map@3": 0.6666666666666666,
                "ndcg@3": 0.7653606369886218,
                "precision@5": 0.6,
                "recall@5": 0.75,
                "hit@5": 1.0,
                "map@5": 0.65,
                "ndcg@5": 0.8871368074784927,
                "reciprocal_rank_observed": 1.0,
                "latency_ms": 5.377167020924389,
                "retrieval_ms": 5.3114999900572
              }
            },
            {
              "system": "dense",
              "question_id": "validation-001",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 1.0,
                "recall@1": 0.3333333333333333,
                "hit@1": 1.0,
                "map@1": 1.0,
                "ndcg@1": 1.0,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.6666666666666666,
                "hit@3": 1.0,
                "map@3": 0.6666666666666666,
                "ndcg@3": 0.9072836011519267,
                "precision@5": 0.6,
                "recall@5": 1.0,
                "hit@5": 1.0,
                "map@5": 0.9166666666666666,
                "ndcg@5": 0.9871451602176229,
                "reciprocal_rank_observed": 1.0,
                "latency_ms": 32.25887502776459,
                "retrieval_ms": 32.095041999127716
              }
            },
            {
              "system": "dense",
              "question_id": "validation-002",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 1.0,
                "recall@1": 0.1111111111111111,
                "hit@1": 1.0,
                "map@1": 1.0,
                "ndcg@1": 0.3333333333333333,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.2222222222222222,
                "hit@3": 1.0,
                "map@3": 0.6666666666666666,
                "ndcg@3": 0.45250815297345076,
                "precision@5": 0.4,
                "recall@5": 0.2222222222222222,
                "hit@5": 1.0,
                "map@5": 0.4,
                "ndcg@5": 0.3583878721927554,
                "reciprocal_rank_observed": 1.0,
                "latency_ms": 29.72845797194168,
                "retrieval_ms": 29.641667031683028
              }
            },
            {
              "system": "dense",
              "question_id": "validation-003",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 0.0,
                "recall@1": 0.0,
                "hit@1": 0.0,
                "map@1": 0.0,
                "ndcg@1": 0.0,
                "precision@3": 0.3333333333333333,
                "recall@3": 0.25,
                "hit@3": 1.0,
                "map@3": 0.16666666666666666,
                "ndcg@3": 0.2960819109658653,
                "precision@5": 0.2,
                "recall@5": 0.25,
                "hit@5": 1.0,
                "map@5": 0.125,
                "ndcg@5": 0.27739411480640186,
                "reciprocal_rank_observed": 0.5,
                "latency_ms": 24.096750013995916,
                "retrieval_ms": 24.009292013943195
              }
            },
            {
              "system": "hybrid",
              "question_id": "validation-001",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 1.0,
                "recall@1": 0.3333333333333333,
                "hit@1": 1.0,
                "map@1": 1.0,
                "ndcg@1": 1.0,
                "precision@3": 1.0,
                "recall@3": 1.0,
                "hit@3": 1.0,
                "map@3": 1.0,
                "ndcg@3": 0.9514426589871553,
                "precision@5": 0.6,
                "recall@5": 1.0,
                "hit@5": 1.0,
                "map@5": 1.0,
                "ndcg@5": 0.9514426589871553,
                "reciprocal_rank_observed": 1.0,
                "latency_ms": 34.82570796040818,
                "retrieval_ms": 34.743209020234644
              }
            },
            {
              "system": "hybrid",
              "question_id": "validation-002",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 1.0,
                "recall@1": 0.1111111111111111,
                "hit@1": 1.0,
                "map@1": 1.0,
                "ndcg@1": 0.3333333333333333,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.2222222222222222,
                "hit@3": 1.0,
                "map@3": 0.6666666666666666,
                "ndcg@3": 0.45250815297345076,
                "precision@5": 0.6,
                "recall@5": 0.3333333333333333,
                "hit@5": 1.0,
                "map@5": 0.55,
                "ndcg@5": 0.41174442233879216,
                "reciprocal_rank_observed": 1.0,
                "latency_ms": 35.62325000530109,
                "retrieval_ms": 35.543125006370246
              }
            },
            {
              "system": "hybrid",
              "question_id": "validation-003",
              "metrics": {
                "failure_rate": 0.0,
                "precision@1": 0.0,
                "recall@1": 0.0,
                "hit@1": 0.0,
                "map@1": 0.0,
                "ndcg@1": 0.0,
                "precision@3": 0.6666666666666666,
                "recall@3": 0.5,
                "hit@3": 1.0,
                "map@3": 0.38888888888888884,
                "ndcg@3": 0.5307212739772436,
                "precision@5": 0.6,
                "recall@5": 0.75,
                "hit@5": 1.0,
                "map@5": 0.47916666666666663,
                "ndcg@5": 0.6865746908316516,
                "reciprocal_rank_observed": 0.5,
                "latency_ms": 34.78062502108514,
                "retrieval_ms": 34.690083004534245
              }
            }
          ],
          "limitations": [
            "Unreported metrics are unscored, never assumed to be zero or perfect.",
            "Review rates depend on reviewer accuracy and complete atomic claim inventories.",
            "HealthSearchQA supplies no gold answers or retrieval relevance judgments.",
            "TrustScore measures evidence strength; only confidence is scored as probability of correctness.",
            "Containment checks cannot establish absence of paraphrase or pretraining leakage.",
            "Bootstrap intervals describe the evaluated sample, not clinical safety."
          ],
          "paired_deltas": [
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "precision@1",
              "delta_a_minus_b": 0.0,
              "ci95": [
                -1.0,
                1.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "precision@3",
              "delta_a_minus_b": 0.1111111111111111,
              "ci95": [
                0.0,
                0.3333333333333333
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "precision@5",
              "delta_a_minus_b": 0.19999999999999998,
              "ci95": [
                0.0,
                0.39999999999999997
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "recall@1",
              "delta_a_minus_b": 0.0462962962962963,
              "ci95": [
                -0.1111111111111111,
                0.25
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "recall@3",
              "delta_a_minus_b": 0.08333333333333333,
              "ci95": [
                0.0,
                0.25
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "recall@5",
              "delta_a_minus_b": 0.2037037037037037,
              "ci95": [
                0.0,
                0.5
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "ndcg@1",
              "delta_a_minus_b": -1.850371707708594e-17,
              "ci95": [
                -0.6666666666666667,
                1.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "ndcg@3",
              "delta_a_minus_b": -0.031199233509640417,
              "ci95": [
                -0.44370160691156035,
                0.4692787260227565
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "ndcg@5",
              "delta_a_minus_b": 0.0931015321761353,
              "ci95": [
                -0.28397848878016774,
                0.6097426926720908
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "dense",
              "metric": "reciprocal_rank_observed",
              "delta_a_minus_b": 0.0,
              "ci95": [
                -0.5,
                0.5
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "precision@1",
              "delta_a_minus_b": 0.0,
              "ci95": [
                -1.0,
                1.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "precision@3",
              "delta_a_minus_b": -0.11111111111111112,
              "ci95": [
                -0.33333333333333337,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "precision@5",
              "delta_a_minus_b": 0.0,
              "ci95": [
                0.0,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "recall@1",
              "delta_a_minus_b": 0.0462962962962963,
              "ci95": [
                -0.1111111111111111,
                0.25
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "recall@3",
              "delta_a_minus_b": -0.11111111111111112,
              "ci95": [
                -0.33333333333333337,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "recall@5",
              "delta_a_minus_b": 0.0,
              "ci95": [
                0.0,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "ndcg@1",
              "delta_a_minus_b": -1.850371707708594e-17,
              "ci95": [
                -0.6666666666666667,
                1.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "ndcg@3",
              "delta_a_minus_b": -0.12413204045850935,
              "ci95": [
                -0.4878606647467889,
                0.23463936301137822
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "ndcg@5",
              "delta_a_minus_b": -0.04917667613747099,
              "ci95": [
                -0.24827598754970015,
                0.2005621166468411
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "bm25",
              "system_b": "hybrid",
              "metric": "reciprocal_rank_observed",
              "delta_a_minus_b": 0.0,
              "ci95": [
                -0.5,
                0.5
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "precision@1",
              "delta_a_minus_b": 0.0,
              "ci95": [
                0.0,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "precision@3",
              "delta_a_minus_b": -0.22222222222222224,
              "ci95": [
                -0.33333333333333337,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "precision@5",
              "delta_a_minus_b": -0.19999999999999998,
              "ci95": [
                -0.39999999999999997,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "recall@1",
              "delta_a_minus_b": 0.0,
              "ci95": [
                0.0,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "recall@3",
              "delta_a_minus_b": -0.19444444444444445,
              "ci95": [
                -0.33333333333333337,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "recall@5",
              "delta_a_minus_b": -0.2037037037037037,
              "ci95": [
                -0.5,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "ndcg@1",
              "delta_a_minus_b": 0.0,
              "ci95": [
                0.0,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "ndcg@3",
              "delta_a_minus_b": -0.09293280694886895,
              "ci95": [
                -0.23463936301137828,
                0.0
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "ndcg@5",
              "delta_a_minus_b": -0.1422782083136063,
              "ci95": [
                -0.4091805760252497,
                0.03570250123046759
              ],
              "n": 3
            },
            {
              "dataset": "curated",
              "split": "validation",
              "system_a": "dense",
              "system_b": "hybrid",
              "metric": "reciprocal_rank_observed",
              "delta_a_minus_b": 0.0,
              "ci95": [
                0.0,
                0.0
              ],
              "n": 3
            }
          ]
        },
        "paired_deltas": [
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "precision@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "precision@3",
            "delta_a_minus_b": 0.1111111111111111,
            "ci95": [
              0.0,
              0.3333333333333333
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "precision@5",
            "delta_a_minus_b": 0.06666666666666665,
            "ci95": [
              0.0,
              0.19999999999999996
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "recall@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "recall@3",
            "delta_a_minus_b": 0.08333333333333333,
            "ci95": [
              0.0,
              0.25
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "recall@5",
            "delta_a_minus_b": 0.08333333333333333,
            "ci95": [
              0.0,
              0.25
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "ndcg@1",
            "delta_a_minus_b": -0.22222222222222224,
            "ci95": [
              -0.6666666666666667,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "ndcg@3",
            "delta_a_minus_b": 0.03688303775657292,
            "ci95": [
              -0.1854327976961465,
              0.2960819109658653
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "ndcg@5",
            "delta_a_minus_b": 0.030653772370085135,
            "ci95": [
              -0.1854327976961465,
              0.2773941148064019
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "precision@3",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "precision@5",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "recall@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "recall@3",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "recall@5",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "ndcg@1",
            "delta_a_minus_b": -0.22222222222222224,
            "ci95": [
              -0.6666666666666667,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "ndcg@3",
            "delta_a_minus_b": 0.026997777759590225,
            "ci95": [
              -0.1368754566833018,
              0.21786878996207248
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "ndcg@5",
            "delta_a_minus_b": -0.015382278460172446,
            "ci95": [
              -0.1368754566833018,
              0.09072862130278447
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "precision@3",
            "delta_a_minus_b": -0.1111111111111111,
            "ci95": [
              -0.3333333333333333,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "precision@5",
            "delta_a_minus_b": -0.06666666666666665,
            "ci95": [
              -0.19999999999999996,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "recall@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "recall@3",
            "delta_a_minus_b": -0.08333333333333333,
            "ci95": [
              -0.25,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "recall@5",
            "delta_a_minus_b": -0.08333333333333333,
            "ci95": [
              -0.25,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "ndcg@1",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "ndcg@3",
            "delta_a_minus_b": -0.009885259996982698,
            "ci95": [
              -0.0782131210037928,
              0.0485573410128447
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "ndcg@5",
            "delta_a_minus_b": -0.04603605083025758,
            "ci95": [
              -0.18666549350361744,
              0.0485573410128447
            ],
            "n": 3
          },
          {
            "dataset": "curated",
            "split": "validation",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": 0.0,
            "ci95": [
              0.0,
              0.0
            ],
            "n": 3
          }
        ],
        "leakage_check": {
          "status": "PASS",
          "findings": [],
          "counts": {
            "PASS": 1,
            "REVIEW": 0,
            "FAIL": 0
          },
          "documents_checked": 13,
          "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
        },
        "release_leakage": {
          "status": "REVIEW",
          "findings": [
            {
              "severity": "REVIEW",
              "question_id": "q002",
              "document_id": "medlineplus-7a5f389e612e88af382c003e4c0ba622f32bcf1a32643b5beb6de929b0e40ac5",
              "reason": "Exact question overlap; inspect FAQ/source context"
            }
          ],
          "counts": {
            "PASS": 0,
            "REVIEW": 1,
            "FAIL": 0
          },
          "documents_checked": 13,
          "corpus_sha256": "7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233"
        },
        "evaluation_release": {
          "eval_version": "v2",
          "question_count": 19,
          "files": {
            "dev.jsonl": {
              "sha256": "2c74e8d8c859e2d42121dce13238d2692574e5ba5e1e2a55c914fda5cf2e247d",
              "questions": 13,
              "document_judgments": 14,
              "section_judgments": 12,
              "review_status": {
                "pending": 13,
                "reviewed": 0,
                "disputed": 0
              }
            },
            "validation.jsonl": {
              "sha256": "b7e57da0a067d42715ae0dbf957d8c01cf167fc8f1f896c277b7cb072fd635e8",
              "questions": 3,
              "document_judgments": 8,
              "section_judgments": 16,
              "review_status": {
                "pending": 0,
                "reviewed": 3,
                "disputed": 0
              }
            },
            "test.jsonl": {
              "sha256": "9853ae5d012e04da8dd306c2978b0ea393f0ed9f5eb5cdd79bef7035e7a05303",
              "questions": 3,
              "document_judgments": 8,
              "section_judgments": 27,
              "review_status": {
                "pending": 0,
                "reviewed": 3,
                "disputed": 0
              }
            }
          },
          "review_sha256": "f376addb4de02a53ae03b9ef5e7f2e2dfafefaca0fd4ba22bee0c2c63c0a0727",
          "sha256": "cc05344b28a47a4b70c7cea5d87664383bd11281741f4fc47b7f2f7f0658c84f"
        },
        "benchmark_inputs": {
          "data/cleaned/expanded_documents.jsonl": "52f5875a2c2c588d2fbae1431c3fb7a1dd2d1955c4328a19f76146b3ee7a5ceb",
          "data/chunks/expanded_chunks.jsonl": "7631f689f430cad84d7d8ceea4eb036795c618d07f733055697c669158f35e05",
          "configs/retrieval.yaml": "0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/agents/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/clustering/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/config.py": "70dfad8ff2b9b9dc629d70f2b02f3d2b420e664314f2af92f6f77f54034d557a",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/__init__.py": "5e5151ca314e0edea70f0891654c7023ed744ed567560c7d45d643c29241223d",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/base.py": "62d7c0b66791ab219c136817206fba9774eec809146ee7acd3ee1bb0f1f65af6",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/import_options.py": "7f6db31e335b16921409538816ec5f193d51f3ff6ee0c785cfa1801be0dc851d",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/importer.py": "768a34d0b284583b28ec2fda1ed0702f8afcb6eb6b1cf02b7d0892a3d4356440",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/loading.py": "000c1af30e34c7eec03232abef8529034db71ecd199ab2fee75a0cce8078fa37",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/models.py": "e34d531a5207b11e4f52d14d721c33a0a8bae7f609c425362d0cc6f1fb23cef8",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/repositories.py": "3b9068531786be223c879796b27ae18dd7f0aafe11d5e8fc64f3e4f58d7e4f74",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/db/session.py": "d6597015ddb474db69bb3fb171729585abbdeaee636ccaa009cd15ccfba64483",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/benchmark_agent.py": "30ff94d29bae066772f2b458d37c56e93c9bbf34557e7ea9cbb4d6ef529576d5",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/dev_bridge.py": "9a73269957bf150622de3e730d212765618f8472a5f7df8725a9413c18fd2943",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/paired.py": "1baa3d6d78c493f3afeb25e1847a94e5ffeba04f8ab08878d69adf376764a14f",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/provenance.py": "e9c9b616851871a311dc66ad7ef5b67a61855043f5809d0e14ae310759cf0301",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/releases.py": "3232b6bda21fa66beb8cc5f8d2f603006620251e7754894d60837610acd7c0f7",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/retrieval_comparison.py": "4db20f281f050709903584ea5e54a0427430b70f4a064f2a3c5b188d39645d1a",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/retrieval_metrics.py": "8969e7c93a7ab7079aabe943e6e294fa68b188a1857d489c223b7ec7d15b9345",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evaluation/section_metrics.py": "7fcdbfab321efcc7b7f32b82cdb8006efcc9cafc0fffe2a0321d2b8e5c88aaaf",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/evidence/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/ingestion/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/ingestion/base.py": "8fad1c04c4597a8c8283530e582f68aa0be35412a0ca9f8e59d2ce025f7d58c0",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/ingestion/corpus.py": "dada5959f5664393464256c9b02ee70e5b708fbad3e1eb24ea5e01c17be5afb7",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/ingestion/medlineplus.py": "78236477bed1b5cc7699a16daf906bcc0ad9d62f32b5689be507d074f23b94fc",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/jsonl.py": "5bcc5c2ae5eb2aa687f223942db256210804fe80329fc731e97f46428014ea77",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/knowledge_graph/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/logging.py": "373a5f001592d0c9dcf7110dc42a12d05d9e565b3695905d76596a4b56dc8565",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/orchestration/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/preprocessing/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/preprocessing/chunking.py": "7359ffaf2119b38cc87848f2c6d603113f1856c2c1ff7d671c6ffed5ae90e640",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/preprocessing/text_cleanup.py": "9e4202aa434bde3114d8a85d6d3d14a56286e96f3bf07b359ecd09c5907b16a9",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/batch_embeddings.py": "e3c1f0a2e7bbda7d14bbe19effa82525d4c7b9fea58a1f6c0e877e1ee820bfbd",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/bm25.py": "2accd6cadea9e871dc4cd11fb07b1b9c7d73b81c9bb6a1b30678a30cbb1815c2",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/config.py": "ec7f1218ca95cb0995c9322f100bba822bfabb6a023bec7fe3671c3e7507bb82",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/dense.py": "1305f63716684ca0b0b2a2b2f11e4807659e0a21efd864f74de90dbf3c762438",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/embeddings.py": "4b4bc420168d2fd2a73ce08bc120fb184674c74924274cdd410e498e7b312519",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/hybrid.py": "f59a175ab7c3003552362c5d71b2c37572001ee43bccb8fd63090c135f27da36",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/retrieval/tokenization.py": "88e7253629fa934e31f0d0968c1c38fd4820edae248b30a594367c0185dd1878",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/__init__.py": "fb53e837e3f7e1418bfba811041d5d54543643fdaf7b5f1797f183b83e267fe5",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/agent.py": "5fe2b3ea1c8488a3bc51bb0faf6f91092f056e80a339eb1a4f4a5b8188d28b21",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/claim.py": "7f76ca224d8579910ff088482f6dd2c4d8846e0486864192a2f4ce18f122c87b",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/common.py": "0200ff3aa9180ab41bb5fe53e63dad1fa124163a3345d149c479a1d735a27911",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/document.py": "a81ec7d57c20c52b18b0416a11286ca21d75470cda9395dada61c06eadfcca9a",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/entity.py": "cb79f168edd514460cd2f9e84f0a6683ffebbbfa706c4600d2d4f4afdb58986c",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/evidence.py": "a41a6d29e93e2ca68fa3acbd6c9aa880240cb8ec6725a6f31fd7ea00c42f299d",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/retrieval.py": "02392cbe2cb19d6e7c84b89ae347d432a85fe3a14405f958f01efa4b9dcb6eaa",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/schemas/state.py": "1b9d33cf7c6db1f6ed57c1e8be56b898bbbf6985d40c1c728bb45468499ec9d0",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/terminology/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/trustscore/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/src/trustmed/verification/__init__.py": "b8608a29d6cf11d3266ebade926b346cbf5544e2b66a59ae27acc4e62e84605e",
          "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/scripts/run_validation_benchmark.py": "34f1eeb8a44b3fec43e51462c4846d427ce5a90894412c3c562bae3735569e66"
        },
        "runtime": {
          "python": "3.12.14",
          "packages": {
            "trustmed-ai": "0.1.0",
            "pydantic": "2.14.3",
            "numpy": "2.5.4",
            "sentence-transformers": "5.7.0",
            "torch": "2.15.0"
          }
        },
        "model_info": {
          "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
          "resolved_revision": "d51b22a1dfa8184e9258074e56e2875e50612dca",
          "device": "cpu",
          "max_seq_length": 512,
          "embedding_dimension": 768
        },
        "source_revision": "0804464f3957668bb8d92a0b6dbcaa4b31b47c92",
        "working_tree_status": [
          " M scripts/run_validation_benchmark.py",
          " M src/trustmed/evaluation/section_metrics.py",
          " M tests/test_validation_benchmark.py",
          "?? data/eval/releases/v2/"
        ],
        "limitations": [
          "Unreported metrics are unscored, never assumed to be zero or perfect.",
          "Review rates depend on reviewer accuracy and complete atomic claim inventories.",
          "HealthSearchQA supplies no gold answers or retrieval relevance judgments.",
          "TrustScore measures evidence strength; only confidence is scored as probability of correctness.",
          "Containment checks cannot establish absence of paraphrase or pretraining leakage.",
          "Bootstrap intervals describe the evaluated sample, not clinical safety.",
          "Validation is a small pilot; intervals do not establish system superiority.",
          "Paired percentile bootstrap resamples questions, not chunks; failures count as zero.",
          "Sections use exact document ID/full path, deduplicated by first occurrence.",
          "Missing section titles form one [unsectioned] region per document.",
          "Section relevance is region-level; a hit may retrieve a different chunk in that region.",
          "MRR is observed at the recorded ranking depth. Hybrid expands candidates with top_k.",
          "nDCG uses binary gain unless explicit reviewed grades are present.",
          "Test questions are used for release verification/leakage checks only.",
          "NFCorpus is a separate external benchmark and is not aggregated here."
        ],
        "source_report": "data/reports/validation_v1_run_001/report.json",
        "source_report_file_sha256": "bde6e7492e3169b5c41a6a4a18a7f591ba466764e00714c5489b82471ad8b7f1",
        "run_configuration_by_system": {
          "bm25": {
            "chunking": {
              "target_words": 220,
              "max_words": 300,
              "overlap_words": 40,
              "min_words": 40,
              "preserve_sections": true
            },
            "bm25": {
              "default_top_k": 5,
              "lowercase": true,
              "remove_stopwords": false,
              "k1": 1.5,
              "b": 0.75
            },
            "hybrid": {
              "rrf_k": 60,
              "candidate_k": 20
            },
            "dense": {
              "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
              "default_top_k": 5,
              "batch_size": 16,
              "device": "cpu",
              "normalize_embeddings": true,
              "cache_dir": null,
              "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
            },
            "cleanup": {
              "enabled": true,
              "version": "medlineplus-clean-v1"
            },
            "evaluation": {
              "ks": [
                1,
                3,
                5
              ]
            },
            "ranking_depth": 205,
            "storage": "file",
            "corpus_encoding": "on_demand",
            "hybrid_effective_candidate_depth": 205
          },
          "dense": {
            "chunking": {
              "target_words": 220,
              "max_words": 300,
              "overlap_words": 40,
              "min_words": 40,
              "preserve_sections": true
            },
            "bm25": {
              "default_top_k": 5,
              "lowercase": true,
              "remove_stopwords": false,
              "k1": 1.5,
              "b": 0.75
            },
            "hybrid": {
              "rrf_k": 60,
              "candidate_k": 20
            },
            "dense": {
              "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
              "default_top_k": 5,
              "batch_size": 16,
              "device": "cpu",
              "normalize_embeddings": true,
              "cache_dir": null,
              "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
            },
            "cleanup": {
              "enabled": true,
              "version": "medlineplus-clean-v1"
            },
            "evaluation": {
              "ks": [
                1,
                3,
                5
              ]
            },
            "ranking_depth": 205,
            "storage": "file",
            "corpus_encoding": "on_demand",
            "hybrid_effective_candidate_depth": 205
          },
          "hybrid": {
            "chunking": {
              "target_words": 220,
              "max_words": 300,
              "overlap_words": 40,
              "min_words": 40,
              "preserve_sections": true
            },
            "bm25": {
              "default_top_k": 5,
              "lowercase": true,
              "remove_stopwords": false,
              "k1": 1.5,
              "b": 0.75
            },
            "hybrid": {
              "rrf_k": 60,
              "candidate_k": 20
            },
            "dense": {
              "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
              "default_top_k": 5,
              "batch_size": 16,
              "device": "cpu",
              "normalize_embeddings": true,
              "cache_dir": null,
              "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
            },
            "cleanup": {
              "enabled": true,
              "version": "medlineplus-clean-v1"
            },
            "evaluation": {
              "ks": [
                1,
                3,
                5
              ]
            },
            "ranking_depth": 205,
            "storage": "file",
            "corpus_encoding": "on_demand",
            "hybrid_effective_candidate_depth": 205
          }
        }
      },
      "nfcorpus_external_test": {
        "schema_version": 1,
        "seed": 573,
        "ks": [
          1,
          3,
          5,
          10,
          100
        ],
        "bootstrap_samples": 500,
        "benchmark_sha256": "c6bdbb05af45de40b2df8034ea1dc09f6055f30e039b47e3ed5b521025f9fccd",
        "predictions_sha256": "d80541c05fa8cd0afe6ba87ee6dcd1786dcc4c0f922ea1764d60dc42934c721c",
        "groups": [
          {
            "system": "bm25",
            "dataset": "nfcorpus",
            "split": "test",
            "questions": 323,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.42724458204334365,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3746130030959752,
                  0.47987616099071206
                ]
              },
              "hit@10": {
                "value": 0.6873065015479877,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.6377708978328174,
                  0.7368421052631579
                ]
              },
              "hit@100": {
                "value": 0.7678018575851393,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.7244582043343654,
                  0.8080495356037152
                ]
              },
              "hit@3": {
                "value": 0.5789473684210527,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.5263157894736842,
                  0.6346749226006192
                ]
              },
              "hit@5": {
                "value": 0.6130030959752322,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.56656346749226,
                  0.6687306501547987
                ]
              },
              "latency_ms": {
                "value": 13.124791779677922,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  11.461484312092821,
                  15.39773888267496
                ]
              },
              "map@1": {
                "value": 0.42724458204334365,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3746130030959752,
                  0.47987616099071206
                ]
              },
              "map@10": {
                "value": 0.22037194556185047,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.19110016374971042,
                  0.25229804494897373
                ]
              },
              "map@100": {
                "value": 0.14737660455719623,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.12291162235824785,
                  0.17452668355968456
                ]
              },
              "map@3": {
                "value": 0.3243894048847609,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2855177158582731,
                  0.3629170966632267
                ]
              },
              "map@5": {
                "value": 0.2709545923632611,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.23736498108015136,
                  0.30512899896800827
                ]
              },
              "ndcg@1": {
                "value": 0.4086687306501548,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3591331269349845,
                  0.45717234262125905
                ]
              },
              "ndcg@10": {
                "value": 0.3070956939134247,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.27495037497815056,
                  0.34217370314851
                ]
              },
              "ndcg@100": {
                "value": 0.26580765421518526,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.23782758337930582,
                  0.29423948662307375
                ]
              },
              "ndcg@3": {
                "value": 0.36395116522281273,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.32378687363234043,
                  0.40305088549693585
                ]
              },
              "ndcg@5": {
                "value": 0.3330291170989167,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2989542671114111,
                  0.3689006415681086
                ]
              },
              "precision@1": {
                "value": 0.42724458204334365,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3746130030959752,
                  0.47987616099071206
                ]
              },
              "precision@10": {
                "value": 0.2154798761609907,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.1891640866873065,
                  0.243343653250774
                ]
              },
              "precision@100": {
                "value": 0.058575851393188855,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.05012383900928793,
                  0.06919504643962848
                ]
              },
              "precision@3": {
                "value": 0.34055727554179566,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.30546955624355004,
                  0.3787409700722394
                ]
              },
              "precision@5": {
                "value": 0.2761609907120743,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.24705882352941178,
                  0.3089783281733746
                ]
              },
              "recall@1": {
                "value": 0.05685358032107415,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.040648647489132286,
                  0.07615958195865058
                ]
              },
              "recall@10": {
                "value": 0.15002291443677657,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.12308385565427848,
                  0.17771253698819178
                ]
              },
              "recall@100": {
                "value": 0.23610111476787615,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.20608794793586155,
                  0.2666741801663579
                ]
              },
              "recall@3": {
                "value": 0.10516039732633857,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.08151218787843807,
                  0.13131149846283685
                ]
              },
              "recall@5": {
                "value": 0.1185062172868704,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.09533489687516054,
                  0.14523161267685547
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.5155248387448877,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.4716805827258377,
                  0.5621300731318991
                ]
              },
              "retrieval_ms": {
                "value": 12.881541231808601,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  11.23768017243813,
                  15.138111654460003
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 24.083417025394738,
                "n": 323
              }
            },
            "retrieval_views": {
              "total_count": 323,
              "success_count": 323,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.42724458204334365,
                "precision@3": 0.34055727554179566,
                "precision@5": 0.2761609907120743,
                "precision@10": 0.2154798761609907,
                "precision@100": 0.058575851393188855,
                "recall@1": 0.05685358032107415,
                "recall@3": 0.10516039732633857,
                "recall@5": 0.1185062172868704,
                "recall@10": 0.15002291443677657,
                "recall@100": 0.23610111476787615,
                "hit@1": 0.42724458204334365,
                "hit@3": 0.5789473684210527,
                "hit@5": 0.6130030959752322,
                "hit@10": 0.6873065015479877,
                "hit@100": 0.7678018575851393,
                "map@1": 0.42724458204334365,
                "map@3": 0.3243894048847609,
                "map@5": 0.2709545923632611,
                "map@10": 0.22037194556185047,
                "map@100": 0.14737660455719623,
                "ndcg@1": 0.4086687306501548,
                "ndcg@3": 0.36395116522281273,
                "ndcg@5": 0.3330291170989167,
                "ndcg@10": 0.3070956939134247,
                "ndcg@100": 0.26580765421518526,
                "reciprocal_rank_observed": 0.5155248387448877
              },
              "all_queries": {
                "precision@1": 0.42724458204334365,
                "precision@3": 0.34055727554179566,
                "precision@5": 0.27616099071207434,
                "precision@10": 0.2154798761609907,
                "precision@100": 0.05857585139318886,
                "recall@1": 0.05685358032107415,
                "recall@3": 0.10516039732633858,
                "recall@5": 0.1185062172868704,
                "recall@10": 0.15002291443677657,
                "recall@100": 0.23610111476787618,
                "hit@1": 0.42724458204334365,
                "hit@3": 0.5789473684210527,
                "hit@5": 0.6130030959752322,
                "hit@10": 0.6873065015479877,
                "hit@100": 0.7678018575851393,
                "map@1": 0.42724458204334365,
                "map@3": 0.3243894048847609,
                "map@5": 0.2709545923632611,
                "map@10": 0.22037194556185047,
                "map@100": 0.14737660455719626,
                "ndcg@1": 0.4086687306501548,
                "ndcg@3": 0.3639511652228127,
                "ndcg@5": 0.3330291170989167,
                "ndcg@10": 0.3070956939134247,
                "ndcg@100": 0.26580765421518526,
                "reciprocal_rank_observed": 0.5155248387448877
              }
            }
          },
          {
            "system": "dense",
            "dataset": "nfcorpus",
            "split": "test",
            "questions": 323,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.44891640866873067,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.4024767801857585,
                  0.5046439628482973
                ]
              },
              "hit@10": {
                "value": 0.7089783281733746,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.6625386996904025,
                  0.7585139318885449
                ]
              },
              "hit@100": {
                "value": 0.848297213622291,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.8080495356037152,
                  0.891640866873065
                ]
              },
              "hit@3": {
                "value": 0.5696594427244582,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.5170278637770898,
                  0.6253869969040248
                ]
              },
              "hit@5": {
                "value": 0.628482972136223,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.5789473684210527,
                  0.6811145510835913
                ]
              },
              "latency_ms": {
                "value": 44.053621269184404,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  42.62884930943949,
                  45.65483447266656
                ]
              },
              "map@1": {
                "value": 0.44891640866873067,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.4024767801857585,
                  0.5046439628482973
                ]
              },
              "map@10": {
                "value": 0.22593640965157993,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.19909483676511538,
                  0.2594665790292725
                ]
              },
              "map@100": {
                "value": 0.15072443478895103,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.1276117913860808,
                  0.17618166857869022
                ]
              },
              "map@3": {
                "value": 0.32920536635706915,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.29325765393876846,
                  0.36945304437564497
                ]
              },
              "map@5": {
                "value": 0.2844341245270038,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2515479876160991,
                  0.3233780529755762
                ]
              },
              "ndcg@1": {
                "value": 0.4262125902992776,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.37564499484004127,
                  0.478844169246646
                ]
              },
              "ndcg@10": {
                "value": 0.32184288185695825,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.29141747349159475,
                  0.3577100962156976
                ]
              },
              "ndcg@100": {
                "value": 0.2979931016683309,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.27120823376127784,
                  0.32621347515925336
                ]
              },
              "ndcg@3": {
                "value": 0.369697125679787,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3315188914512357,
                  0.4106726168942604
                ]
              },
              "ndcg@5": {
                "value": 0.347735741064234,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.31256194310631336,
                  0.3851203572723057
                ]
              },
              "precision@1": {
                "value": 0.44891640866873067,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.4024767801857585,
                  0.5046439628482973
                ]
              },
              "precision@10": {
                "value": 0.2368421052631579,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.20866873065015482,
                  0.2647058823529412
                ]
              },
              "precision@100": {
                "value": 0.0739938080495356,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.06390092879256966,
                  0.08603715170278638
                ]
              },
              "precision@3": {
                "value": 0.3457172342621259,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3095975232198142,
                  0.38183694530443757
                ]
              },
              "precision@5": {
                "value": 0.3021671826625387,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.26811145510835915,
                  0.3343653250773994
                ]
              },
              "recall@1": {
                "value": 0.05372658900472322,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.0377628496380446,
                  0.07236519035318938
                ]
              },
              "recall@10": {
                "value": 0.155036070273325,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.12948489664939306,
                  0.1835188800371846
                ]
              },
              "recall@100": {
                "value": 0.2977445083132707,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.26701219184738645,
                  0.3292236095562191
                ]
              },
              "recall@3": {
                "value": 0.08907099083732618,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.06947552854537666,
                  0.11232068717899286
                ]
              },
              "recall@5": {
                "value": 0.1114914296179829,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.09074613601989968,
                  0.1372379125361595
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.5367514195528361,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.49417029967657045,
                  0.5848717533703213
                ]
              },
              "retrieval_ms": {
                "value": 43.54514098753605,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  42.12296748391119,
                  45.137620109873005
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 44.335292011965066,
                "n": 323
              }
            },
            "retrieval_views": {
              "total_count": 323,
              "success_count": 323,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.44891640866873067,
                "precision@3": 0.3457172342621259,
                "precision@5": 0.3021671826625387,
                "precision@10": 0.2368421052631579,
                "precision@100": 0.0739938080495356,
                "recall@1": 0.05372658900472322,
                "recall@3": 0.08907099083732618,
                "recall@5": 0.1114914296179829,
                "recall@10": 0.155036070273325,
                "recall@100": 0.2977445083132707,
                "hit@1": 0.44891640866873067,
                "hit@3": 0.5696594427244582,
                "hit@5": 0.628482972136223,
                "hit@10": 0.7089783281733746,
                "hit@100": 0.848297213622291,
                "map@1": 0.44891640866873067,
                "map@3": 0.32920536635706915,
                "map@5": 0.2844341245270038,
                "map@10": 0.22593640965157993,
                "map@100": 0.15072443478895103,
                "ndcg@1": 0.4262125902992776,
                "ndcg@3": 0.369697125679787,
                "ndcg@5": 0.347735741064234,
                "ndcg@10": 0.32184288185695825,
                "ndcg@100": 0.2979931016683309,
                "reciprocal_rank_observed": 0.5367514195528361
              },
              "all_queries": {
                "precision@1": 0.44891640866873067,
                "precision@3": 0.34571723426212586,
                "precision@5": 0.3021671826625387,
                "precision@10": 0.23684210526315788,
                "precision@100": 0.0739938080495356,
                "recall@1": 0.05372658900472322,
                "recall@3": 0.08907099083732618,
                "recall@5": 0.1114914296179829,
                "recall@10": 0.155036070273325,
                "recall@100": 0.2977445083132707,
                "hit@1": 0.44891640866873067,
                "hit@3": 0.5696594427244582,
                "hit@5": 0.628482972136223,
                "hit@10": 0.7089783281733746,
                "hit@100": 0.848297213622291,
                "map@1": 0.44891640866873067,
                "map@3": 0.32920536635706915,
                "map@5": 0.2844341245270038,
                "map@10": 0.2259364096515799,
                "map@100": 0.15072443478895103,
                "ndcg@1": 0.42621259029927755,
                "ndcg@3": 0.369697125679787,
                "ndcg@5": 0.347735741064234,
                "ndcg@10": 0.32184288185695825,
                "ndcg@100": 0.2979931016683309,
                "reciprocal_rank_observed": 0.5367514195528361
              }
            }
          },
          {
            "system": "hybrid",
            "dataset": "nfcorpus",
            "split": "test",
            "questions": 323,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.47987616099071206,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.42105263157894735,
                  0.5356037151702786
                ]
              },
              "hit@10": {
                "value": 0.7151702786377709,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.6687306501547987,
                  0.7616099071207431
                ]
              },
              "hit@100": {
                "value": 0.8421052631578947,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.8018575851393189,
                  0.8823529411764706
                ]
              },
              "hit@3": {
                "value": 0.6222910216718266,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.5696594427244582,
                  0.6780185758513931
                ]
              },
              "hit@5": {
                "value": 0.6811145510835913,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.631578947368421,
                  0.7337461300309598
                ]
              },
              "latency_ms": {
                "value": 90.29176571509504,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  86.88658343620119,
                  93.79499545248785
                ]
              },
              "map@1": {
                "value": 0.47987616099071206,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.42105263157894735,
                  0.5356037151702786
                ]
              },
              "map@10": {
                "value": 0.2529803266335774,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.22235122119023046,
                  0.2863185537372844
                ]
              },
              "map@100": {
                "value": 0.1734954452552097,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.14736617267263608,
                  0.201324659204328
                ]
              },
              "map@3": {
                "value": 0.3627450980392157,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.32146542827657376,
                  0.4011007911936704
                ]
              },
              "map@5": {
                "value": 0.3081372549019608,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2714293085655315,
                  0.34459752321981424
                ]
              },
              "ndcg@1": {
                "value": 0.44685242518059853,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3931888544891641,
                  0.5036119711042312
                ]
              },
              "ndcg@10": {
                "value": 0.3452486062228607,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.3115740069428915,
                  0.3799213595911063
                ]
              },
              "ndcg@100": {
                "value": 0.3193187758837896,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2910452809324427,
                  0.3479685358659056
                ]
              },
              "ndcg@3": {
                "value": 0.3987507929141323,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.35697901464005305,
                  0.43906117922382876
                ]
              },
              "ndcg@5": {
                "value": 0.37165291050501115,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.33486053506200636,
                  0.4101449034720012
                ]
              },
              "precision@1": {
                "value": 0.47987616099071206,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.42105263157894735,
                  0.5356037151702786
                ]
              },
              "precision@10": {
                "value": 0.2501547987616099,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.22321981424148607,
                  0.27925696594427246
                ]
              },
              "precision@100": {
                "value": 0.07879256965944273,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.06814241486068112,
                  0.09164086687306501
                ]
              },
              "precision@3": {
                "value": 0.37977296181630543,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.34055727554179566,
                  0.4169246646026832
                ]
              },
              "precision@5": {
                "value": 0.3188854489164087,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2835913312693499,
                  0.3504643962848297
                ]
              },
              "recall@1": {
                "value": 0.060536708642217045,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.04398405434144967,
                  0.07996359119569156
                ]
              },
              "recall@10": {
                "value": 0.1681117357705014,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.1396327565990369,
                  0.19711178484970066
                ]
              },
              "recall@100": {
                "value": 0.31070800626206724,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.2796100093459384,
                  0.3417015495058751
                ]
              },
              "recall@3": {
                "value": 0.1137019161488884,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.08845485286361471,
                  0.14211966571961462
                ]
              },
              "recall@5": {
                "value": 0.13311642939438906,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.10773750127538041,
                  0.1598578051035121
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.5677557631865429,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  0.518481506415774,
                  0.6155782226743379
                ]
              },
              "retrieval_ms": {
                "value": 89.61706847527667,
                "n": 323,
                "coverage": 1.0,
                "ci95": [
                  86.21052938445699,
                  93.10111644585551
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 172.84541600383818,
                "n": 323
              }
            },
            "retrieval_views": {
              "total_count": 323,
              "success_count": 323,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.47987616099071206,
                "precision@3": 0.37977296181630543,
                "precision@5": 0.3188854489164087,
                "precision@10": 0.2501547987616099,
                "precision@100": 0.07879256965944273,
                "recall@1": 0.060536708642217045,
                "recall@3": 0.1137019161488884,
                "recall@5": 0.13311642939438906,
                "recall@10": 0.1681117357705014,
                "recall@100": 0.31070800626206724,
                "hit@1": 0.47987616099071206,
                "hit@3": 0.6222910216718266,
                "hit@5": 0.6811145510835913,
                "hit@10": 0.7151702786377709,
                "hit@100": 0.8421052631578947,
                "map@1": 0.47987616099071206,
                "map@3": 0.3627450980392157,
                "map@5": 0.3081372549019608,
                "map@10": 0.2529803266335774,
                "map@100": 0.1734954452552097,
                "ndcg@1": 0.44685242518059853,
                "ndcg@3": 0.3987507929141323,
                "ndcg@5": 0.37165291050501115,
                "ndcg@10": 0.3452486062228607,
                "ndcg@100": 0.3193187758837896,
                "reciprocal_rank_observed": 0.5677557631865429
              },
              "all_queries": {
                "precision@1": 0.47987616099071206,
                "precision@3": 0.37977296181630543,
                "precision@5": 0.3188854489164087,
                "precision@10": 0.2501547987616099,
                "precision@100": 0.07879256965944272,
                "recall@1": 0.060536708642217045,
                "recall@3": 0.1137019161488884,
                "recall@5": 0.13311642939438906,
                "recall@10": 0.1681117357705014,
                "recall@100": 0.31070800626206724,
                "hit@1": 0.47987616099071206,
                "hit@3": 0.6222910216718266,
                "hit@5": 0.6811145510835913,
                "hit@10": 0.7151702786377709,
                "hit@100": 0.8421052631578947,
                "map@1": 0.47987616099071206,
                "map@3": 0.3627450980392157,
                "map@5": 0.3081372549019608,
                "map@10": 0.2529803266335774,
                "map@100": 0.17349544525520974,
                "ndcg@1": 0.4468524251805986,
                "ndcg@3": 0.3987507929141323,
                "ndcg@5": 0.37165291050501115,
                "ndcg@10": 0.3452486062228607,
                "ndcg@100": 0.3193187758837896,
                "reciprocal_rank_observed": 0.5677557631865429
              }
            }
          }
        ],
        "paired_deltas": [
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "precision@1",
            "delta_a_minus_b": -0.021671826625386997,
            "ci95": [
              -0.07120743034055728,
              0.030959752321981424
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "ndcg@10",
            "delta_a_minus_b": -0.014747187943533507,
            "ci95": [
              -0.03464386550638955,
              0.006173491131445755
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "map@100",
            "delta_a_minus_b": -0.0033478302317547872,
            "ci95": [
              -0.0167289036864903,
              0.008985925118906363
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "recall@100",
            "delta_a_minus_b": -0.06164339354539452,
            "ci95": [
              -0.08169372187992782,
              -0.039219685461099295
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": -0.05263157894736842,
            "ci95": [
              -0.08668730650154799,
              -0.018575851393188854
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "ndcg@10",
            "delta_a_minus_b": -0.03815291230943593,
            "ci95": [
              -0.05009944854239262,
              -0.026428166934887986
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "map@100",
            "delta_a_minus_b": -0.02611884069801349,
            "ci95": [
              -0.0354618263365756,
              -0.01797744940774955
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "recall@100",
            "delta_a_minus_b": -0.07460689149419109,
            "ci95": [
              -0.09296920223081492,
              -0.05623890190956024
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": -0.030959752321981424,
            "ci95": [
              -0.07430340557275542,
              0.015479876160990712
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "ndcg@10",
            "delta_a_minus_b": -0.023405724365902426,
            "ci95": [
              -0.03944840153877924,
              -0.009399006688362447
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "map@100",
            "delta_a_minus_b": -0.022771010466258703,
            "ci95": [
              -0.032287233733824076,
              -0.013863134905657003
            ],
            "n": 323
          },
          {
            "dataset": "nfcorpus",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "recall@100",
            "delta_a_minus_b": -0.01296349794879657,
            "ci95": [
              -0.021536611706046746,
              -0.0038132362742293122
            ],
            "n": 323
          }
        ],
        "leakage_check": {
          "status": "REVIEW",
          "findings": [
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-2450",
              "document_id": "MED-1178",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1429",
              "document_id": "MED-1381",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1429",
              "document_id": "MED-1559",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1690",
              "document_id": "MED-1878",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1429",
              "document_id": "MED-4057",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1690",
              "document_id": "MED-4599",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1690",
              "document_id": "MED-4674",
              "reason": "Exact question overlap; inspect FAQ/source context"
            },
            {
              "severity": "REVIEW",
              "question_id": "nfcorpus:PLAIN-1262",
              "document_id": "MED-5293",
              "reason": "Exact question overlap; inspect FAQ/source context"
            }
          ],
          "counts": {
            "PASS": 0,
            "REVIEW": 8,
            "FAIL": 0
          },
          "documents_checked": 3633,
          "corpus_sha256": "284132175d060c9e5b9e21897a90ae549c4e2f47c73a81db19187e20f327d0d7"
        },
        "dataset_manifest": {
          "dataset": "BEIR NFCorpus",
          "split": "test",
          "source": "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/nfcorpus.zip",
          "archive_md5": "a89dba18a62ef92f7d323ec890a0d38d",
          "archive_sha256": "efe5be03f8c5b86a5870102d0599d227c8c6e2484328e68c6522560385671b0b",
          "config_sha256": "0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af",
          "documents": 3633,
          "chunks": 4153,
          "questions": 323,
          "qrels": 12334
        },
        "inputs_sha256": {
          "data/benchmarks/nfcorpus_test/documents.jsonl": "cfad0e3c3f35a4958d09ff11e9444d46b52928fb4035baba4f4ca654d61d2278",
          "data/benchmarks/nfcorpus_test/chunks.jsonl": "57aa8ec2929dbd2150631027fd7b5dfbc4d9946ce8aab7c77b99500747bace45",
          "data/benchmarks/nfcorpus_test/questions.jsonl": "1d9f986d701fbc0e6b7d5ab64d7c7e726f6d2fc3c4bd0a9ba43c227e639ca049",
          "data/benchmarks/nfcorpus_test/manifest.json": "c5ab4d01a260f8c8a618bd7034799fcfad30feea09d35f85b81dc53b42fc4f1b",
          "configs/retrieval.yaml": "0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af",
          "data/reports/nfcorpus_all/predictions.jsonl": "c91950eebffa6d36e37578c14bb98e04bca2a07f7ae8c8ada39654bb30123f3c"
        },
        "runtime": {
          "python": "3.12.14",
          "packages": {
            "trustmed-ai": "0.1.0",
            "numpy": "2.5.4",
            "pydantic": "2.14.3",
            "torch": "2.15.0",
            "sentence-transformers": "5.7.0"
          }
        },
        "model_info": {
          "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
          "resolved_revision": "d51b22a1dfa8184e9258074e56e2875e50612dca",
          "device": "cpu",
          "max_seq_length": 512,
          "embedding_dimension": 768
        },
        "index_build_ms": null,
        "retrieval_protocol": {
          "ranking_unit": "unique document IDs ordered by first chunk hit",
          "max_chunks": 1000,
          "evidence_saved_per_query": 0,
          "relevance": "positive graded test qrels; no train/dev qrels passed to adapters"
        },
        "limitations": [
          "Unreported metrics are unscored, never assumed to be zero or perfect.",
          "Review rates depend on reviewer accuracy and complete atomic claim inventories.",
          "HealthSearchQA supplies no gold answers or retrieval relevance judgments.",
          "TrustScore measures evidence strength; only confidence is scored as probability of correctness.",
          "Containment checks cannot establish absence of paraphrase or pretraining leakage.",
          "Bootstrap intervals describe the evaluated sample, not clinical safety."
        ],
        "source_report": "data/reports/nfcorpus_2026_11_10_final/report.json",
        "source_report_file_sha256": "790087bf1dee498f9d43e2130178ebf84a9034fc2f01c36fc787073c7b2546d4",
        "run_configuration_by_system": {
          "bm25": {
            "task": "retrieval",
            "retrieval_config": {
              "chunking": {
                "target_words": 220,
                "max_words": 300,
                "overlap_words": 40,
                "min_words": 40,
                "preserve_sections": true
              },
              "bm25": {
                "default_top_k": 5,
                "lowercase": true,
                "remove_stopwords": false,
                "k1": 1.5,
                "b": 0.75
              },
              "hybrid": {
                "rrf_k": 60,
                "candidate_k": 20
              },
              "dense": {
                "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                "default_top_k": 5,
                "batch_size": 16,
                "device": "cpu",
                "normalize_embeddings": true,
                "cache_dir": null,
                "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
              },
              "cleanup": {
                "enabled": true,
                "version": "medlineplus-clean-v1"
              },
              "evaluation": {
                "ks": [
                  1,
                  3,
                  5
                ]
              }
            },
            "max_chunks": 1000
          },
          "dense": {
            "task": "retrieval",
            "retrieval_config": {
              "chunking": {
                "target_words": 220,
                "max_words": 300,
                "overlap_words": 40,
                "min_words": 40,
                "preserve_sections": true
              },
              "bm25": {
                "default_top_k": 5,
                "lowercase": true,
                "remove_stopwords": false,
                "k1": 1.5,
                "b": 0.75
              },
              "hybrid": {
                "rrf_k": 60,
                "candidate_k": 20
              },
              "dense": {
                "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                "default_top_k": 5,
                "batch_size": 16,
                "device": "cpu",
                "normalize_embeddings": true,
                "cache_dir": null,
                "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
              },
              "cleanup": {
                "enabled": true,
                "version": "medlineplus-clean-v1"
              },
              "evaluation": {
                "ks": [
                  1,
                  3,
                  5
                ]
              }
            },
            "max_chunks": 1000
          },
          "hybrid": {
            "task": "retrieval",
            "retrieval_config": {
              "chunking": {
                "target_words": 220,
                "max_words": 300,
                "overlap_words": 40,
                "min_words": 40,
                "preserve_sections": true
              },
              "bm25": {
                "default_top_k": 5,
                "lowercase": true,
                "remove_stopwords": false,
                "k1": 1.5,
                "b": 0.75
              },
              "hybrid": {
                "rrf_k": 60,
                "candidate_k": 20
              },
              "dense": {
                "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                "default_top_k": 5,
                "batch_size": 16,
                "device": "cpu",
                "normalize_embeddings": true,
                "cache_dir": null,
                "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
              },
              "cleanup": {
                "enabled": true,
                "version": "medlineplus-clean-v1"
              },
              "evaluation": {
                "ks": [
                  1,
                  3,
                  5
                ]
              }
            },
            "max_chunks": 1000
          }
        }
      },
      "historical_five_document_development": {
        "schema_version": 1,
        "seed": 573,
        "ks": [
          1,
          3,
          5
        ],
        "bootstrap_samples": 1000,
        "benchmark_sha256": "f98c33d6034cdc9c7cba152f4e162a49159fc05cd87149f4231e3a0002470bb2",
        "predictions_sha256": "feeb4260a8f68425aaa016b95c485f22592ea17f94b95718ec53419622ee81ad",
        "groups": [
          {
            "system": "bm25",
            "dataset": "curated",
            "split": "dev",
            "questions": 13,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "latency_ms": {
                "value": 0.7574167774202158,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.6933623136809239,
                  0.8277149351600271
                ]
              },
              "precision@1": {
                "value": 0.6923076923076923,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.46153846153846156,
                  0.9230769230769231
                ]
              },
              "precision@3": {
                "value": 0.358974358974359,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  0.41025641025641024
                ]
              },
              "precision@5": {
                "value": 0.2153846153846154,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.2,
                  0.24615384615384617
                ]
              },
              "recall@1": {
                "value": 0.6538461538461539,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.38461538461538464,
                  0.8846153846153846
                ]
              },
              "recall@3": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "recall@5": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.8461538461538461,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.7307692307692307,
                  0.9615384615384616
                ]
              },
              "retrieval_ms": {
                "value": 0.7469007620014824,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.6834712963049802,
                  0.816474543311275
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 1.0815419955179095,
                "n": 13
              }
            },
            "retrieval_views": {
              "total_count": 13,
              "success_count": 13,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.6923076923076923,
                "precision@3": 0.358974358974359,
                "precision@5": 0.2153846153846154,
                "recall@1": 0.6538461538461539,
                "recall@3": 1.0,
                "recall@5": 1.0,
                "reciprocal_rank_observed": 0.8461538461538461
              },
              "all_queries": {
                "precision@1": 0.6923076923076923,
                "precision@3": 0.3589743589743589,
                "precision@5": 0.2153846153846154,
                "recall@1": 0.6538461538461539,
                "recall@3": 1.0,
                "recall@5": 1.0,
                "reciprocal_rank_observed": 0.8461538461538461
              }
            }
          },
          {
            "system": "dense",
            "dataset": "curated",
            "split": "dev",
            "questions": 13,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "latency_ms": {
                "value": 18.98548384913458,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  18.431112085146687,
                  19.522073450319184
                ]
              },
              "precision@1": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "precision@3": {
                "value": 0.358974358974359,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  0.41025641025641024
                ]
              },
              "precision@5": {
                "value": 0.2153846153846154,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.2,
                  0.24615384615384617
                ]
              },
              "recall@1": {
                "value": 0.9615384615384616,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.8846153846153846,
                  1.0
                ]
              },
              "recall@3": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "recall@5": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 18.970977685127693,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  18.416477685185292,
                  19.50775331351906
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 20.741833024658263,
                "n": 13
              }
            },
            "retrieval_views": {
              "total_count": 13,
              "success_count": 13,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 1.0,
                "precision@3": 0.358974358974359,
                "precision@5": 0.2153846153846154,
                "recall@1": 0.9615384615384616,
                "recall@3": 1.0,
                "recall@5": 1.0,
                "reciprocal_rank_observed": 1.0
              },
              "all_queries": {
                "precision@1": 1.0,
                "precision@3": 0.3589743589743589,
                "precision@5": 0.2153846153846154,
                "recall@1": 0.9615384615384616,
                "recall@3": 1.0,
                "recall@5": 1.0,
                "reciprocal_rank_observed": 1.0
              }
            }
          },
          {
            "system": "hybrid",
            "dataset": "curated",
            "split": "dev",
            "questions": 13,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "latency_ms": {
                "value": 22.37446144527684,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  21.553910373208616,
                  23.170259431935847
                ]
              },
              "precision@1": {
                "value": 0.9230769230769231,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.7692307692307693,
                  1.0
                ]
              },
              "precision@3": {
                "value": 0.358974358974359,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.3333333333333333,
                  0.41025641025641024
                ]
              },
              "precision@5": {
                "value": 0.2153846153846154,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.2,
                  0.24615384615384617
                ]
              },
              "recall@1": {
                "value": 0.8846153846153846,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.6923076923076923,
                  1.0
                ]
              },
              "recall@3": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "recall@5": {
                "value": 1.0,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9615384615384616,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  0.8846153846153846,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 22.359477459059026,
                "n": 13,
                "coverage": 1.0,
                "ci95": [
                  21.539070540501807,
                  23.155112374717227
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 25.457249954342842,
                "n": 13
              }
            },
            "retrieval_views": {
              "total_count": 13,
              "success_count": 13,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.9230769230769231,
                "precision@3": 0.358974358974359,
                "precision@5": 0.2153846153846154,
                "recall@1": 0.8846153846153846,
                "recall@3": 1.0,
                "recall@5": 1.0,
                "reciprocal_rank_observed": 0.9615384615384616
              },
              "all_queries": {
                "precision@1": 0.9230769230769231,
                "precision@3": 0.3589743589743589,
                "precision@5": 0.2153846153846154,
                "recall@1": 0.8846153846153846,
                "recall@3": 1.0,
                "recall@5": 1.0,
                "reciprocal_rank_observed": 0.9615384615384616
              }
            }
          }
        ],
        "sections": {
          "bm25": {
            "judged": 11,
            "total": 13,
            "coverage": 0.8461538461538461,
            "metrics": {
              "precision@1": 0.36363636363636365,
              "recall@1": 0.3181818181818182,
              "precision@3": 0.2727272727272727,
              "recall@3": 0.7272727272727273,
              "precision@5": 0.16363636363636364,
              "recall@5": 0.7272727272727273,
              "reciprocal_rank_observed": 0.5541125541125541
            },
            "per_question": [
              {
                "question_id": "q001",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.5
                }
              },
              {
                "question_id": "q002",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.5
                }
              },
              {
                "question_id": "q003",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q004",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 0.5,
                  "precision@3": 0.6666666666666666,
                  "recall@3": 1.0,
                  "precision@5": 0.4,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q005",
                "metrics": null
              },
              {
                "question_id": "q006",
                "metrics": null
              },
              {
                "question_id": "q007",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q008",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.3333333333333333
                }
              },
              {
                "question_id": "q009",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q010",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.3333333333333333
                }
              },
              {
                "question_id": "q011",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.0,
                  "recall@3": 0.0,
                  "precision@5": 0.0,
                  "recall@5": 0.0,
                  "reciprocal_rank_observed": 0.14285714285714285
                }
              },
              {
                "question_id": "q012",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.0,
                  "recall@3": 0.0,
                  "precision@5": 0.0,
                  "recall@5": 0.0,
                  "reciprocal_rank_observed": 0.14285714285714285
                }
              },
              {
                "question_id": "q013",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.0,
                  "recall@3": 0.0,
                  "precision@5": 0.0,
                  "recall@5": 0.0,
                  "reciprocal_rank_observed": 0.14285714285714285
                }
              }
            ]
          },
          "dense": {
            "judged": 11,
            "total": 13,
            "coverage": 0.8461538461538461,
            "metrics": {
              "precision@1": 0.9090909090909091,
              "recall@1": 0.8636363636363636,
              "precision@3": 0.3333333333333333,
              "recall@3": 0.9090909090909091,
              "precision@5": 0.2181818181818182,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 0.9318181818181818
            },
            "per_question": [
              {
                "question_id": "q001",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q002",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q003",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q004",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 0.5,
                  "precision@3": 0.6666666666666666,
                  "recall@3": 1.0,
                  "precision@5": 0.4,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q005",
                "metrics": null
              },
              {
                "question_id": "q006",
                "metrics": null
              },
              {
                "question_id": "q007",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q008",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q009",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q010",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q011",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q012",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.0,
                  "recall@3": 0.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.25
                }
              },
              {
                "question_id": "q013",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              }
            ]
          },
          "hybrid": {
            "judged": 11,
            "total": 13,
            "coverage": 0.8461538461538461,
            "metrics": {
              "precision@1": 0.6363636363636364,
              "recall@1": 0.5909090909090909,
              "precision@3": 0.30303030303030304,
              "recall@3": 0.8181818181818182,
              "precision@5": 0.18181818181818182,
              "recall@5": 0.8181818181818182,
              "reciprocal_rank_observed": 0.7251082251082251
            },
            "per_question": [
              {
                "question_id": "q001",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q002",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q003",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q004",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 0.5,
                  "precision@3": 0.6666666666666666,
                  "recall@3": 1.0,
                  "precision@5": 0.4,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q005",
                "metrics": null
              },
              {
                "question_id": "q006",
                "metrics": null
              },
              {
                "question_id": "q007",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q008",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.3333333333333333
                }
              },
              {
                "question_id": "q009",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q010",
                "metrics": {
                  "precision@1": 1.0,
                  "recall@1": 1.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 1.0
                }
              },
              {
                "question_id": "q011",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.0,
                  "recall@3": 0.0,
                  "precision@5": 0.0,
                  "recall@5": 0.0,
                  "reciprocal_rank_observed": 0.16666666666666666
                }
              },
              {
                "question_id": "q012",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.0,
                  "recall@3": 0.0,
                  "precision@5": 0.0,
                  "recall@5": 0.0,
                  "reciprocal_rank_observed": 0.14285714285714285
                }
              },
              {
                "question_id": "q013",
                "metrics": {
                  "precision@1": 0.0,
                  "recall@1": 0.0,
                  "precision@3": 0.3333333333333333,
                  "recall@3": 1.0,
                  "precision@5": 0.2,
                  "recall@5": 1.0,
                  "reciprocal_rank_observed": 0.3333333333333333
                }
              }
            ]
          }
        },
        "leakage_check": {
          "status": "REVIEW",
          "findings": [
            {
              "severity": "REVIEW",
              "question_id": "q002",
              "document_id": "medlineplus-7a5f389e612e88af382c003e4c0ba622f32bcf1a32643b5beb6de929b0e40ac5",
              "reason": "Exact question overlap; inspect FAQ/source context"
            }
          ],
          "counts": {
            "PASS": 0,
            "REVIEW": 1,
            "FAIL": 0
          },
          "documents_checked": 5,
          "corpus_sha256": "88bad16299cc9c55d7f1a8dddc3c36d45b10353301588f22564198ddeafda1e6"
        },
        "benchmark_inputs": {
          "data/cleaned/medlineplus_documents.jsonl": "29d706d9c5a61b3a9f77fb3086b969e111879867522fa77745b92523d41d9ace",
          "data/chunks/medlineplus_chunks.jsonl": "2b7c638ef71c438ead9d0135b11317abeef4dc3919241fad545994bcedf4bb5e",
          "data/eval/dev_retrieval_questions.jsonl": "f683379ea57d6f8ff7428b7a816829d5049e2532e42f667694d26fa000ed6329",
          "data/eval/dev_retrieval_judgments_v2.jsonl": "c79338372e003c0d1281d3706aed427d807b5c9c21103d9d90d5c7e815b72b62",
          "configs/retrieval.yaml": "0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af"
        },
        "runtime": {
          "python": "3.12.14",
          "packages": {
            "trustmed-ai": "0.1.0",
            "pydantic": "2.14.3",
            "numpy": "2.5.4",
            "sentence-transformers": "5.7.0",
            "torch": "2.15.0"
          }
        },
        "model_info": {
          "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
          "resolved_revision": "d51b22a1dfa8184e9258074e56e2875e50612dca",
          "device": "cpu",
          "max_seq_length": 512,
          "embedding_dimension": 768
        },
        "limitations": [
          "Unreported metrics are unscored, never assumed to be zero or perfect.",
          "Review rates depend on reviewer accuracy and complete atomic claim inventories.",
          "HealthSearchQA supplies no gold answers or retrieval relevance judgments.",
          "TrustScore measures evidence strength; only confidence is scored as probability of correctness.",
          "Containment checks cannot establish absence of paraphrase or pretraining leakage.",
          "Bootstrap intervals describe the evaluated sample, not clinical safety."
        ],
        "source_report": "data/reports/benchmark_2026_11_10_final/report.json",
        "source_report_file_sha256": "6ca65d61575507ebe186a4a8bbafaa2ff66e850bb97c410a89d805915ca080fd",
        "run_configuration_by_system": {
          "bm25": {
            "chunking": {
              "target_words": 220,
              "max_words": 300,
              "overlap_words": 40,
              "min_words": 40,
              "preserve_sections": true
            },
            "bm25": {
              "default_top_k": 5,
              "lowercase": true,
              "remove_stopwords": false,
              "k1": 1.5,
              "b": 0.75
            },
            "hybrid": {
              "rrf_k": 60,
              "candidate_k": 20
            },
            "dense": {
              "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
              "default_top_k": 5,
              "batch_size": 16,
              "device": "cpu",
              "normalize_embeddings": true,
              "cache_dir": null,
              "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
            },
            "cleanup": {
              "enabled": true,
              "version": "medlineplus-clean-v1"
            },
            "evaluation": {
              "ks": [
                1,
                3,
                5
              ]
            }
          },
          "dense": {
            "chunking": {
              "target_words": 220,
              "max_words": 300,
              "overlap_words": 40,
              "min_words": 40,
              "preserve_sections": true
            },
            "bm25": {
              "default_top_k": 5,
              "lowercase": true,
              "remove_stopwords": false,
              "k1": 1.5,
              "b": 0.75
            },
            "hybrid": {
              "rrf_k": 60,
              "candidate_k": 20
            },
            "dense": {
              "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
              "default_top_k": 5,
              "batch_size": 16,
              "device": "cpu",
              "normalize_embeddings": true,
              "cache_dir": null,
              "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
            },
            "cleanup": {
              "enabled": true,
              "version": "medlineplus-clean-v1"
            },
            "evaluation": {
              "ks": [
                1,
                3,
                5
              ]
            }
          },
          "hybrid": {
            "chunking": {
              "target_words": 220,
              "max_words": 300,
              "overlap_words": 40,
              "min_words": 40,
              "preserve_sections": true
            },
            "bm25": {
              "default_top_k": 5,
              "lowercase": true,
              "remove_stopwords": false,
              "k1": 1.5,
              "b": 0.75
            },
            "hybrid": {
              "rrf_k": 60,
              "candidate_k": 20
            },
            "dense": {
              "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
              "default_top_k": 5,
              "batch_size": 16,
              "device": "cpu",
              "normalize_embeddings": true,
              "cache_dir": null,
              "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
            },
            "cleanup": {
              "enabled": true,
              "version": "medlineplus-clean-v1"
            },
            "evaluation": {
              "ks": [
                1,
                3,
                5
              ]
            }
          }
        }
      },
      "route_pilot_source_linked_proxy": {
        "schema_version": 1,
        "seed": 573,
        "ks": [
          1,
          5,
          10
        ],
        "bootstrap_samples": 500,
        "benchmark_sha256": "0085052f1a1224b4515f6796bf0c5c2a7fe4ed7a92a65e3103fe3c685207c834",
        "predictions_sha256": "c7821410cabe8bcfaef4135049d26c30dce424a835ccea2d367af44b01edb77e",
        "groups": [
          {
            "system": "bm25",
            "dataset": "curated",
            "split": "dev",
            "questions": 40,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.875,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.775,
                  0.95
                ]
              },
              "hit@10": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "hit@5": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 14.355892651656177,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  14.04144162661396,
                  14.651685403077863
                ]
              },
              "map@1": {
                "value": 0.875,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.775,
                  0.95
                ]
              },
              "map@10": {
                "value": 0.905,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8175,
                  0.9675
                ]
              },
              "map@5": {
                "value": 0.905,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8175,
                  0.9675
                ]
              },
              "ndcg@1": {
                "value": 0.875,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.775,
                  0.95
                ]
              },
              "ndcg@10": {
                "value": 0.9162178078594364,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8407732438392864,
                  0.97544456402015
                ]
              },
              "ndcg@5": {
                "value": 0.9162178078594364,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8407732438392864,
                  0.97544456402015
                ]
              },
              "precision@1": {
                "value": 0.875,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.775,
                  0.95
                ]
              },
              "precision@10": {
                "value": 0.095,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.08750000000000001,
                  0.1
                ]
              },
              "precision@5": {
                "value": 0.19,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.17500000000000002,
                  0.2
                ]
              },
              "recall@1": {
                "value": 0.875,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.775,
                  0.95
                ]
              },
              "recall@10": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9076388888888889,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8241666666666667,
                  0.9675
                ]
              },
              "retrieval_ms": {
                "value": 14.128615673689637,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  13.81696567259496,
                  14.422387551167049
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 15.956125047523528,
                "n": 40
              }
            },
            "retrieval_views": {
              "total_count": 40,
              "success_count": 40,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.875,
                "precision@5": 0.19,
                "precision@10": 0.095,
                "recall@1": 0.875,
                "recall@5": 0.95,
                "recall@10": 0.95,
                "hit@1": 0.875,
                "hit@5": 0.95,
                "hit@10": 0.95,
                "map@1": 0.875,
                "map@5": 0.905,
                "map@10": 0.905,
                "ndcg@1": 0.875,
                "ndcg@5": 0.9162178078594364,
                "ndcg@10": 0.9162178078594364,
                "reciprocal_rank_observed": 0.9076388888888889
              },
              "all_queries": {
                "precision@1": 0.875,
                "precision@5": 0.19,
                "precision@10": 0.095,
                "recall@1": 0.875,
                "recall@5": 0.95,
                "recall@10": 0.95,
                "hit@1": 0.875,
                "hit@5": 0.95,
                "hit@10": 0.95,
                "map@1": 0.875,
                "map@5": 0.905,
                "map@10": 0.905,
                "ndcg@1": 0.875,
                "ndcg@5": 0.9162178078594364,
                "ndcg@10": 0.9162178078594364,
                "reciprocal_rank_observed": 0.9076388888888889
              }
            }
          },
          {
            "system": "bm25",
            "dataset": "curated",
            "split": "test",
            "questions": 80,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.9,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.825,
                  0.95
                ]
              },
              "hit@10": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.925,
                  1.0
                ]
              },
              "hit@5": {
                "value": 0.95,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9,
                  0.9875
                ]
              },
              "latency_ms": {
                "value": 21.873882824729662,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  16.28094168845564,
                  28.362261422444135
                ]
              },
              "map@1": {
                "value": 0.9,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.825,
                  0.95
                ]
              },
              "map@10": {
                "value": 0.9189930555555555,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8512152777777777,
                  0.9666666666666667
                ]
              },
              "map@5": {
                "value": 0.9160416666666666,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8470833333333333,
                  0.965
                ]
              },
              "ndcg@1": {
                "value": 0.9,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.825,
                  0.95
                ]
              },
              "ndcg@10": {
                "value": 0.9320619248916138,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.873753323968038,
                  0.9732669139518348
                ]
              },
              "ndcg@5": {
                "value": 0.9243557389859924,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8632252269800939,
                  0.9697423609056356
                ]
              },
              "precision@1": {
                "value": 0.9,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.825,
                  0.95
                ]
              },
              "precision@10": {
                "value": 0.0975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.0925,
                  0.1
                ]
              },
              "precision@5": {
                "value": 0.19,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.18000000000000002,
                  0.1975
                ]
              },
              "recall@1": {
                "value": 0.9,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.825,
                  0.95
                ]
              },
              "recall@10": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.925,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.95,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9,
                  0.9875
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9206101884226884,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8551051379176379,
                  0.9666666666666667
                ]
              },
              "retrieval_ms": {
                "value": 21.614866686286405,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  16.040954796335427,
                  28.098871894326294
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 98.31587498774752,
                "n": 80
              }
            },
            "retrieval_views": {
              "total_count": 80,
              "success_count": 80,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.9,
                "precision@5": 0.19,
                "precision@10": 0.0975,
                "recall@1": 0.9,
                "recall@5": 0.95,
                "recall@10": 0.975,
                "hit@1": 0.9,
                "hit@5": 0.95,
                "hit@10": 0.975,
                "map@1": 0.9,
                "map@5": 0.9160416666666666,
                "map@10": 0.9189930555555555,
                "ndcg@1": 0.9,
                "ndcg@5": 0.9243557389859924,
                "ndcg@10": 0.9320619248916138,
                "reciprocal_rank_observed": 0.9206101884226884
              },
              "all_queries": {
                "precision@1": 0.9,
                "precision@5": 0.19,
                "precision@10": 0.0975,
                "recall@1": 0.9,
                "recall@5": 0.95,
                "recall@10": 0.975,
                "hit@1": 0.9,
                "hit@5": 0.95,
                "hit@10": 0.975,
                "map@1": 0.9,
                "map@5": 0.9160416666666666,
                "map@10": 0.9189930555555555,
                "ndcg@1": 0.9,
                "ndcg@5": 0.9243557389859924,
                "ndcg@10": 0.9320619248916138,
                "reciprocal_rank_observed": 0.9206101884226884
              }
            }
          },
          {
            "system": "dense",
            "dataset": "curated",
            "split": "dev",
            "questions": 40,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "hit@10": {
                "value": 1.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@5": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 47.293092698964756,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  36.50401136983419,
                  64.748570600932
                ]
              },
              "map@1": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "map@10": {
                "value": 0.9569444444444445,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8930555555555556,
                  1.0
                ]
              },
              "map@5": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "ndcg@1": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "ndcg@10": {
                "value": 0.9664309295693001,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.9167670388163007,
                  1.0
                ]
              },
              "ndcg@5": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "precision@1": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "precision@10": {
                "value": 0.1,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.1,
                  0.1
                ]
              },
              "precision@5": {
                "value": 0.19,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.17500000000000002,
                  0.2
                ]
              },
              "recall@1": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "recall@10": {
                "value": 1.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.95,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9569444444444445,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8930555555555556,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 46.94923960050801,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  36.17776349565247,
                  64.3792082744767
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 45.84695800440386,
                "n": 40
              }
            },
            "retrieval_views": {
              "total_count": 40,
              "success_count": 40,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.95,
                "precision@5": 0.19,
                "precision@10": 0.1,
                "recall@1": 0.95,
                "recall@5": 0.95,
                "recall@10": 1.0,
                "hit@1": 0.95,
                "hit@5": 0.95,
                "hit@10": 1.0,
                "map@1": 0.95,
                "map@5": 0.95,
                "map@10": 0.9569444444444445,
                "ndcg@1": 0.95,
                "ndcg@5": 0.95,
                "ndcg@10": 0.9664309295693001,
                "reciprocal_rank_observed": 0.9569444444444445
              },
              "all_queries": {
                "precision@1": 0.95,
                "precision@5": 0.19,
                "precision@10": 0.1,
                "recall@1": 0.95,
                "recall@5": 0.95,
                "recall@10": 1.0,
                "hit@1": 0.95,
                "hit@5": 0.95,
                "hit@10": 1.0,
                "map@1": 0.95,
                "map@5": 0.95,
                "map@10": 0.9569444444444445,
                "ndcg@1": 0.95,
                "ndcg@5": 0.95,
                "ndcg@10": 0.9664309295693,
                "reciprocal_rank_observed": 0.9569444444444445
              }
            }
          },
          {
            "system": "dense",
            "dataset": "curated",
            "split": "test",
            "questions": 80,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9375,
                  1.0
                ]
              },
              "hit@10": {
                "value": 0.9875,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9625,
                  1.0
                ]
              },
              "hit@5": {
                "value": 0.9875,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9625,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 46.36732970902813,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  37.54031673379359,
                  58.382338045339566
                ]
              },
              "map@1": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9375,
                  1.0
                ]
              },
              "map@10": {
                "value": 0.98125,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.95,
                  1.0
                ]
              },
              "map@5": {
                "value": 0.98125,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.95,
                  1.0
                ]
              },
              "ndcg@1": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9375,
                  1.0
                ]
              },
              "ndcg@10": {
                "value": 0.9828866219196433,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.95,
                  1.0
                ]
              },
              "ndcg@5": {
                "value": 0.9828866219196433,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.95,
                  1.0
                ]
              },
              "precision@1": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9375,
                  1.0
                ]
              },
              "precision@10": {
                "value": 0.09875,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.09625,
                  0.1
                ]
              },
              "precision@5": {
                "value": 0.1975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.1925,
                  0.2
                ]
              },
              "recall@1": {
                "value": 0.975,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9375,
                  1.0
                ]
              },
              "recall@10": {
                "value": 0.9875,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9625,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.9875,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9625,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9817934782608696,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9516304347826087,
                  1.0
                ]
              },
              "retrieval_ms": {
                "value": 45.986756776983384,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  37.16574687423417,
                  57.99140366652864
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 47.96895798062906,
                "n": 80
              }
            },
            "retrieval_views": {
              "total_count": 80,
              "success_count": 80,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.975,
                "precision@5": 0.1975,
                "precision@10": 0.09875,
                "recall@1": 0.975,
                "recall@5": 0.9875,
                "recall@10": 0.9875,
                "hit@1": 0.975,
                "hit@5": 0.9875,
                "hit@10": 0.9875,
                "map@1": 0.975,
                "map@5": 0.98125,
                "map@10": 0.98125,
                "ndcg@1": 0.975,
                "ndcg@5": 0.9828866219196433,
                "ndcg@10": 0.9828866219196433,
                "reciprocal_rank_observed": 0.9817934782608696
              },
              "all_queries": {
                "precision@1": 0.975,
                "precision@5": 0.1975,
                "precision@10": 0.09875,
                "recall@1": 0.975,
                "recall@5": 0.9875,
                "recall@10": 0.9875,
                "hit@1": 0.975,
                "hit@5": 0.9875,
                "hit@10": 0.9875,
                "map@1": 0.975,
                "map@5": 0.98125,
                "map@10": 0.98125,
                "ndcg@1": 0.975,
                "ndcg@5": 0.9828866219196432,
                "ndcg@10": 0.9828866219196432,
                "reciprocal_rank_observed": 0.9817934782608695
              }
            }
          },
          {
            "system": "hybrid",
            "dataset": "curated",
            "split": "dev",
            "questions": 40,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.9,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8,
                  0.975
                ]
              },
              "hit@10": {
                "value": 1.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "hit@5": {
                "value": 0.975,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.925,
                  1.0
                ]
              },
              "latency_ms": {
                "value": 83.47611868521199,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  66.33318121312186,
                  109.66155830828939
                ]
              },
              "map@1": {
                "value": 0.9,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8,
                  0.975
                ]
              },
              "map@10": {
                "value": 0.9416666666666667,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8833333333333333,
                  0.9875
                ]
              },
              "map@5": {
                "value": 0.9375,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  0.9875
                ]
              },
              "ndcg@1": {
                "value": 0.9,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8,
                  0.975
                ]
              },
              "ndcg@10": {
                "value": 0.9562249111955599,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.9124498223911197,
                  0.9907732438392864
                ]
              },
              "ndcg@5": {
                "value": 0.9473197315178593,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8880929753571457,
                  0.9907732438392864
                ]
              },
              "precision@1": {
                "value": 0.9,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8,
                  0.975
                ]
              },
              "precision@10": {
                "value": 0.1,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.1,
                  0.1
                ]
              },
              "precision@5": {
                "value": 0.195,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.185,
                  0.2
                ]
              },
              "recall@1": {
                "value": 0.9,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8,
                  0.975
                ]
              },
              "recall@10": {
                "value": 1.0,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  1.0,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.975,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.925,
                  1.0
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9416666666666667,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  0.8833333333333333,
                  0.9875
                ]
              },
              "retrieval_ms": {
                "value": 83.20114055095473,
                "n": 40,
                "coverage": 1.0,
                "ci95": [
                  66.05976763094077,
                  109.38041762419743
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 69.18129202676937,
                "n": 40
              }
            },
            "retrieval_views": {
              "total_count": 40,
              "success_count": 40,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.9,
                "precision@5": 0.195,
                "precision@10": 0.1,
                "recall@1": 0.9,
                "recall@5": 0.975,
                "recall@10": 1.0,
                "hit@1": 0.9,
                "hit@5": 0.975,
                "hit@10": 1.0,
                "map@1": 0.9,
                "map@5": 0.9375,
                "map@10": 0.9416666666666667,
                "ndcg@1": 0.9,
                "ndcg@5": 0.9473197315178593,
                "ndcg@10": 0.9562249111955599,
                "reciprocal_rank_observed": 0.9416666666666667
              },
              "all_queries": {
                "precision@1": 0.9,
                "precision@5": 0.195,
                "precision@10": 0.1,
                "recall@1": 0.9,
                "recall@5": 0.975,
                "recall@10": 1.0,
                "hit@1": 0.9,
                "hit@5": 0.975,
                "hit@10": 1.0,
                "map@1": 0.9,
                "map@5": 0.9375,
                "map@10": 0.9416666666666667,
                "ndcg@1": 0.9,
                "ndcg@5": 0.9473197315178593,
                "ndcg@10": 0.9562249111955599,
                "reciprocal_rank_observed": 0.9416666666666667
              }
            }
          },
          {
            "system": "hybrid",
            "dataset": "curated",
            "split": "test",
            "questions": 80,
            "metrics": {
              "failure_rate": {
                "value": 0.0,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.0,
                  0.0
                ]
              },
              "hit@1": {
                "value": 0.925,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8625,
                  0.975
                ]
              },
              "hit@10": {
                "value": 0.9625,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9125,
                  1.0
                ]
              },
              "hit@5": {
                "value": 0.9375,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  0.9875
                ]
              },
              "latency_ms": {
                "value": 91.08691680376069,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  71.5670080135169,
                  111.61691890374641
                ]
              },
              "map@1": {
                "value": 0.925,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8625,
                  0.975
                ]
              },
              "map@10": {
                "value": 0.9302777777777778,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8663888888888889,
                  0.9777777777777777
                ]
              },
              "map@5": {
                "value": 0.9275,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8625,
                  0.9775
                ]
              },
              "ndcg@1": {
                "value": 0.925,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8625,
                  0.975
                ]
              },
              "ndcg@10": {
                "value": 0.9373614099820313,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8795584800544943,
                  0.9825257498915996
                ]
              },
              "ndcg@5": {
                "value": 0.9298356600904317,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8645069802712954,
                  0.9798356600904318
                ]
              },
              "precision@1": {
                "value": 0.925,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8625,
                  0.975
                ]
              },
              "precision@10": {
                "value": 0.09625,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.09125000000000001,
                  0.1
                ]
              },
              "precision@5": {
                "value": 0.1875,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.17500000000000002,
                  0.1975
                ]
              },
              "recall@1": {
                "value": 0.925,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.8625,
                  0.975
                ]
              },
              "recall@10": {
                "value": 0.9625,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.9125,
                  1.0
                ]
              },
              "recall@5": {
                "value": 0.9375,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.875,
                  0.9875
                ]
              },
              "reciprocal_rank_observed": {
                "value": 0.9334173465423465,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  0.87563277000777,
                  0.9785416666666666
                ]
              },
              "retrieval_ms": {
                "value": 90.80741713551106,
                "n": 80,
                "coverage": 1.0,
                "ci95": [
                  71.2976770599198,
                  111.33818278685794
                ]
              },
              "confidence_ece_10_bins": {
                "value": null,
                "n": 0
              },
              "confidence_brier": {
                "value": null,
                "n": 0
              },
              "trustscore_evidence_pearson": {
                "value": null,
                "n": 0
              },
              "latency_p95_ms": {
                "value": 376.7744170036167,
                "n": 80
              }
            },
            "retrieval_views": {
              "total_count": 80,
              "success_count": 80,
              "coverage": 1.0,
              "failure_rate": 0.0,
              "success_only": {
                "precision@1": 0.925,
                "precision@5": 0.1875,
                "precision@10": 0.09625,
                "recall@1": 0.925,
                "recall@5": 0.9375,
                "recall@10": 0.9625,
                "hit@1": 0.925,
                "hit@5": 0.9375,
                "hit@10": 0.9625,
                "map@1": 0.925,
                "map@5": 0.9275,
                "map@10": 0.9302777777777778,
                "ndcg@1": 0.925,
                "ndcg@5": 0.9298356600904317,
                "ndcg@10": 0.9373614099820313,
                "reciprocal_rank_observed": 0.9334173465423465
              },
              "all_queries": {
                "precision@1": 0.925,
                "precision@5": 0.1875,
                "precision@10": 0.09625,
                "recall@1": 0.925,
                "recall@5": 0.9375,
                "recall@10": 0.9625,
                "hit@1": 0.925,
                "hit@5": 0.9375,
                "hit@10": 0.9625,
                "map@1": 0.925,
                "map@5": 0.9275,
                "map@10": 0.9302777777777778,
                "ndcg@1": 0.925,
                "ndcg@5": 0.9298356600904318,
                "ndcg@10": 0.9373614099820313,
                "reciprocal_rank_observed": 0.9334173465423465
              }
            }
          }
        ],
        "paired_proxy_deltas": [
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "precision@1",
            "delta_a_minus_b": -0.075,
            "ci95": [
              -0.175,
              0.0
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "recall@5",
            "delta_a_minus_b": 0.0,
            "ci95": [
              -0.075,
              0.075
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": -0.049305555555555554,
            "ci95": [
              -0.12833333333333333,
              0.01944444444444444
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": -0.025,
            "ci95": [
              -0.075,
              0.0
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "recall@5",
            "delta_a_minus_b": -0.025,
            "ci95": [
              -0.075,
              0.0
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": -0.034027777777777775,
            "ci95": [
              -0.07333333333333333,
              -0.0075
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": 0.05,
            "ci95": [
              -0.025,
              0.15
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "recall@5",
            "delta_a_minus_b": -0.025,
            "ci95": [
              -0.075,
              0.0
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "dev",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": 0.015277777777777779,
            "ci95": [
              -0.041666666666666664,
              0.06527777777777778
            ],
            "n": 40
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "precision@1",
            "delta_a_minus_b": -0.075,
            "ci95": [
              -0.1625,
              -0.0125
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "recall@5",
            "delta_a_minus_b": -0.0375,
            "ci95": [
              -0.1,
              0.0125
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "bm25",
            "system_b": "dense",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": -0.061183289838181144,
            "ci95": [
              -0.12930416202155331,
              -0.010770455390020608
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": -0.025,
            "ci95": [
              -0.075,
              0.025
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "recall@5",
            "delta_a_minus_b": 0.0125,
            "ci95": [
              -0.025,
              0.0625
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "bm25",
            "system_b": "hybrid",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": -0.012807158119658121,
            "ci95": [
              -0.048724747474747476,
              0.02523382867132867
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "precision@1",
            "delta_a_minus_b": 0.05,
            "ci95": [
              0.0,
              0.1125
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "recall@5",
            "delta_a_minus_b": 0.05,
            "ci95": [
              0.0125,
              0.1125
            ],
            "n": 80
          },
          {
            "dataset": "curated",
            "split": "test",
            "system_a": "dense",
            "system_b": "hybrid",
            "metric": "reciprocal_rank_observed",
            "delta_a_minus_b": 0.04837613171852302,
            "ci95": [
              0.00486111111111111,
              0.10402249923989054
            ],
            "n": 80
          }
        ],
        "proxy_route_groups": [
          {
            "split": "dev",
            "route": "clinical",
            "system": "bm25",
            "n": 14,
            "metrics": {
              "precision@1": 0.8571428571428571,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 0.9071428571428571
            }
          },
          {
            "split": "dev",
            "route": "clinical",
            "system": "dense",
            "n": 14,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "dev",
            "route": "clinical",
            "system": "hybrid",
            "n": 14,
            "metrics": {
              "precision@1": 0.8571428571428571,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 0.9285714285714286
            }
          },
          {
            "split": "dev",
            "route": "drug",
            "system": "bm25",
            "n": 13,
            "metrics": {
              "precision@1": 0.8461538461538461,
              "recall@5": 0.8461538461538461,
              "reciprocal_rank_observed": 0.8542735042735042
            }
          },
          {
            "split": "dev",
            "route": "drug",
            "system": "dense",
            "n": 13,
            "metrics": {
              "precision@1": 0.8461538461538461,
              "recall@5": 0.8461538461538461,
              "reciprocal_rank_observed": 0.8675213675213675
            }
          },
          {
            "split": "dev",
            "route": "drug",
            "system": "hybrid",
            "n": 13,
            "metrics": {
              "precision@1": 0.8461538461538461,
              "recall@5": 0.9230769230769231,
              "reciprocal_rank_observed": 0.8974358974358975
            }
          },
          {
            "split": "dev",
            "route": "lab",
            "system": "bm25",
            "n": 13,
            "metrics": {
              "precision@1": 0.9230769230769231,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 0.9615384615384616
            }
          },
          {
            "split": "dev",
            "route": "lab",
            "system": "dense",
            "n": 13,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "dev",
            "route": "lab",
            "system": "hybrid",
            "n": 13,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "test",
            "route": "clinical",
            "system": "bm25",
            "n": 26,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "test",
            "route": "clinical",
            "system": "dense",
            "n": 26,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "test",
            "route": "clinical",
            "system": "hybrid",
            "n": 26,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "test",
            "route": "drug",
            "system": "bm25",
            "n": 27,
            "metrics": {
              "precision@1": 0.7407407407407407,
              "recall@5": 0.8518518518518519,
              "reciprocal_rank_observed": 0.7894622866845089
            }
          },
          {
            "split": "test",
            "route": "drug",
            "system": "dense",
            "n": 27,
            "metrics": {
              "precision@1": 0.9259259259259259,
              "recall@5": 0.9629629629629629,
              "reciprocal_rank_observed": 0.9460547504025765
            }
          },
          {
            "split": "test",
            "route": "drug",
            "system": "hybrid",
            "n": 27,
            "metrics": {
              "precision@1": 0.7777777777777778,
              "recall@5": 0.8148148148148148,
              "reciprocal_rank_observed": 0.802718063829175
            }
          },
          {
            "split": "test",
            "route": "lab",
            "system": "bm25",
            "n": 27,
            "metrics": {
              "precision@1": 0.9629629629629629,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 0.9753086419753086
            }
          },
          {
            "split": "test",
            "route": "lab",
            "system": "dense",
            "n": 27,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          },
          {
            "split": "test",
            "route": "lab",
            "system": "hybrid",
            "n": 27,
            "metrics": {
              "precision@1": 1.0,
              "recall@5": 1.0,
              "reciprocal_rank_observed": 1.0
            }
          }
        ],
        "leakage_check": {
          "status": "PASS",
          "findings": [],
          "counts": {
            "PASS": 1,
            "REVIEW": 0,
            "FAIL": 0
          },
          "documents_checked": 120,
          "corpus_sha256": "8a46b79384ea00456f5617ad232cca2876a7e48d430e892fa5140b16fca176b7"
        },
        "pilot_manifest": {
          "protocol": "route-pilot-v1-source-link-proxy",
          "medquad_revision": "577bd37b96c02d1833b2c9eed2de9f96964e96cb",
          "medquad_archive_sha256": "161d948f8ce8f82accca1f5769a512dff2a01af2b3004d48f2b3da2758a38a09",
          "source_pages": 120,
          "chunks": 681,
          "questions": 120,
          "splits": {
            "dev": 40,
            "test": 80
          },
          "routes": {
            "clinical": 40,
            "drug": 40,
            "lab": 40
          },
          "frozen_questions_sha256": "79fdffe81d05aa43b85ac8dcb20ef1ff07f925a56bcdb39e9f20579ab09a964c",
          "config_sha256": "0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af",
          "fetch_failures": [
            {
              "route": "drug",
              "url": "https://medlineplus.gov/druginfo/meds/a615017.html",
              "reason": "HTTPError"
            }
          ]
        },
        "judgment_status": "source_link_proxy_unreviewed",
        "passage_review_status": "awaiting_two_independent_reviewers",
        "inputs_sha256": {
          "data/benchmarks/route_pilot_v1/documents.jsonl": "ecc256715c27379d919a9923757ec041e83ba5a4241e85d8cc1c6aa19efcb3fe",
          "data/benchmarks/route_pilot_v1/chunks.jsonl": "2b555a27c7474cdfed645a8623828f32212edc32d58b4fdf1913abcf66fdc932",
          "data/benchmarks/route_pilot_v1/questions.jsonl": "79fdffe81d05aa43b85ac8dcb20ef1ff07f925a56bcdb39e9f20579ab09a964c",
          "data/benchmarks/route_pilot_v1/manifest.json": "5531332786ed16b2d9f24b633d1f57627b9d15d1975a8d98ebd33426e36e006e",
          "configs/retrieval.yaml": "0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af",
          "data/eval/route_pilot_v1.jsonl": "79fdffe81d05aa43b85ac8dcb20ef1ff07f925a56bcdb39e9f20579ab09a964c"
        },
        "model_info": {
          "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
          "resolved_revision": "d51b22a1dfa8184e9258074e56e2875e50612dca",
          "device": "cpu",
          "max_seq_length": 512,
          "embedding_dimension": 768
        },
        "limitations": [
          "Unreported metrics are unscored, never assumed to be zero or perfect.",
          "Review rates depend on reviewer accuracy and complete atomic claim inventories.",
          "HealthSearchQA supplies no gold answers or retrieval relevance judgments.",
          "TrustScore measures evidence strength; only confidence is scored as probability of correctness.",
          "Containment checks cannot establish absence of paraphrase or pretraining leakage.",
          "Bootstrap intervals describe the evaluated sample, not clinical safety."
        ],
        "source_report": "data/reports/route_pilot_v1_run_2026_11_10/report.json",
        "source_report_file_sha256": "df272423632ec73d4107ab51a5ce509b7e4e022d8bea6d07174e31556decda66",
        "run_configuration_by_system": {
          "bm25": {
            "task": "retrieval",
            "pilot": "route-pilot-v1",
            "retrieval_config": {
              "chunking": {
                "target_words": 220,
                "max_words": 300,
                "overlap_words": 40,
                "min_words": 40,
                "preserve_sections": true
              },
              "bm25": {
                "default_top_k": 5,
                "lowercase": true,
                "remove_stopwords": false,
                "k1": 1.5,
                "b": 0.75
              },
              "hybrid": {
                "rrf_k": 60,
                "candidate_k": 20
              },
              "dense": {
                "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                "default_top_k": 5,
                "batch_size": 16,
                "device": "cpu",
                "normalize_embeddings": true,
                "cache_dir": null,
                "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
              },
              "cleanup": {
                "enabled": true,
                "version": "medlineplus-clean-v1"
              },
              "evaluation": {
                "ks": [
                  1,
                  3,
                  5
                ]
              }
            }
          },
          "dense": {
            "task": "retrieval",
            "pilot": "route-pilot-v1",
            "retrieval_config": {
              "chunking": {
                "target_words": 220,
                "max_words": 300,
                "overlap_words": 40,
                "min_words": 40,
                "preserve_sections": true
              },
              "bm25": {
                "default_top_k": 5,
                "lowercase": true,
                "remove_stopwords": false,
                "k1": 1.5,
                "b": 0.75
              },
              "hybrid": {
                "rrf_k": 60,
                "candidate_k": 20
              },
              "dense": {
                "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                "default_top_k": 5,
                "batch_size": 16,
                "device": "cpu",
                "normalize_embeddings": true,
                "cache_dir": null,
                "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
              },
              "cleanup": {
                "enabled": true,
                "version": "medlineplus-clean-v1"
              },
              "evaluation": {
                "ks": [
                  1,
                  3,
                  5
                ]
              }
            }
          },
          "hybrid": {
            "task": "retrieval",
            "pilot": "route-pilot-v1",
            "retrieval_config": {
              "chunking": {
                "target_words": 220,
                "max_words": 300,
                "overlap_words": 40,
                "min_words": 40,
                "preserve_sections": true
              },
              "bm25": {
                "default_top_k": 5,
                "lowercase": true,
                "remove_stopwords": false,
                "k1": 1.5,
                "b": 0.75
              },
              "hybrid": {
                "rrf_k": 60,
                "candidate_k": 20
              },
              "dense": {
                "model_name": "sentence-transformers/multi-qa-mpnet-base-cos-v1",
                "default_top_k": 5,
                "batch_size": 16,
                "device": "cpu",
                "normalize_embeddings": true,
                "cache_dir": null,
                "revision": "d51b22a1dfa8184e9258074e56e2875e50612dca"
              },
              "cleanup": {
                "enabled": true,
                "version": "medlineplus-clean-v1"
              },
              "evaluation": {
                "ks": [
                  1,
                  3,
                  5
                ]
              }
            }
          }
        }
      }
    },
    "documented_engineering_checks": {
      "saved_vector_parity": {
        "source": "docs/saved_embedding_retrieval.md",
        "status": "prior documented measurement; not rerun in validation",
        "development_queries": 13,
        "dense_full_chunk_ranking_matches": 13,
        "dense_full_document_ranking_matches": 13,
        "hybrid_full_chunk_ranking_matches": 13,
        "hybrid_full_document_ranking_matches": 13
      },
      "storage_parity": {
        "source": "team integration handoff at 4ab88fc and docs/postgresql_persistence.md",
        "status": "team-reported parity for BM25/Dense/Hybrid on 13 development queries; local parity JSON not supplied; not independently rerun here"
      },
      "sol": {
        "source": "docs/sol_full_embeddings.md",
        "job": 841469,
        "shape": [
          205,
          768
        ],
        "dtype": "float32",
        "elapsed": "00:04:48",
        "status": "COMPLETED 0:0; prior documented run"
      },
      "local_checks": {
        "passed": 110,
        "skipped": 1,
        "skip": "live PostgreSQL integration not configured",
        "ruff_lint": "PASS",
        "ruff_format": "PASS",
        "whitespace": "PASS"
      }
    },
    "contents": "All available aggregate metrics, paired comparisons and provenance; validation also retains per-question results. Full larger-benchmark predictions/diagnostics stay in the named local run directories."
  },
  "source_inputs": {
    "/Users/sanskarsrivastava/Desktop/CSE/Trustmed-AI/docs/results_2026_11_10.json": "6a48fb913864f2fd398298171bca955c6db9009a546333b9c3b08a2c7a747559"
  }
}
```
