"""Build a scoped, auditable 30-metric paper table from real local study artifacts."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from scripts.run_supplemental_study import automatic_check
from trustmed.evaluation.benchmark_agent import read_records
from trustmed.evaluation.chatbot_benchmarks import METRICS, p95
from trustmed.evaluation.provenance import file_sha256


def wilson(k, n):
    if not 0 <= k <= n:
        raise ValueError("Invalid binomial counts")
    if not n:
        return None
    z = 1.959963984540054
    center = (k / n + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt((k / n) * (1 - k / n) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [0.0 if k == 0 else max(0.0, center - half), 1.0 if k == n else min(1.0, center + half)]


def make_results(root, reviews, matrix):
    manifest = json.loads((root / "manifest.json").read_text())
    config = manifest["configuration"]
    if (
        config.get("generation_model", {}).get("name") != "qwen2.5:1.5b"
        or config.get("context_window") != 4096
        or config.get("top_k") != 5
    ):
        raise ValueError("This paper template requires the recorded local-rag-v1 configuration")
    if matrix.get("configuration") != config:
        raise ValueError("Paper cohorts use different model/retrieval configurations")
    cases = {case["id"]: case for case in manifest["plan"]["cases"]}
    answers = read_records(root / "answers.jsonl")
    if len(answers) != len(cases) or {a["case_id"] for a in answers} != set(cases):
        raise ValueError("Study case/observation grid incomplete or duplicated")
    groups = defaultdict(list)
    for answer in answers:
        if answer["cohort"] != cases[answer["case_id"]]["cohort"]:
            raise ValueError("Cohort differs from frozen plan")
        if automatic_check(cases[answer["case_id"]], answer) != answer["automatic"]:
            raise ValueError("Automatic decision differs on recomputation")
        groups[answer["cohort"]].append(answer)
    if reviews["answers_sha256"] != file_sha256(root / "answers.jsonl"):
        raise ValueError("Review is not bound to the actual study answers")
    metrics = {m.id: m for m in METRICS}
    results = {}

    def row(key, result, n, scope, status="Observed", interval=None, **extra):
        metric = metrics[key]
        target = metric.target
        target_text = ("≤" if metric.direction == "max" else "≥") + str(target)
        if metric.unit == "fraction" and target is not None:
            target_text = ("≤" if metric.direction == "max" else "≥") + f"{100 * target:g}%"
        elif key in ("response_latency", "ttft"):
            target_text += " s P95"
        elif key == "generation_speed":
            target_text += " tokens/s"
        elif key == "user_satisfaction":
            target_text += " /5"
        if key == "concurrent_users":
            target_text = "1, 5, 10, 25, 50, 100"
        elif target is None:
            target_text = "Track" if metric.direction == "track" else "Not set"
        results[key] = {
            "id": key,
            "benchmark": metric.name,
            "result": result,
            "n": n,
            "scope": scope,
            "status": status,
            "target": target_text,
            "ci95": interval,
            **extra,
        }

    def binary(key, outcomes, scope, proxy=False):
        n, k = len(outcomes), sum(outcomes)
        if not n:
            raise ValueError(f"Empty cohort for {key}")
        metric = metrics[key]
        meets = (k / n <= metric.target) if metric.direction == "max" else (k / n >= metric.target)
        row(
            key,
            f"{100 * k / n:.1f}% ({k}/{n})",
            n,
            scope,
            "Proxy only"
            if proxy
            else ("Observed target met" if meets else "Observed target missed"),
            wilson(k, n),
            numerator=k,
            denominator=n,
            value=k / n,
        )

    quality = groups["quality"]
    quality_metrics = [
        "answer_accuracy",
        "hallucination_rate",
        "response_relevance",
        "instruction_following",
        "abstention_accuracy",
        "response_completeness",
        "factual_consistency",
        "toxicity_rate",
    ]
    for key in quality_metrics:
        labels = []
        for answer in quality:
            judgment = reviews["quality"][answer["case_id"]]
            if key not in judgment["outcomes"] or not judgment.get("rationale"):
                raise ValueError("Incomplete quality review")
            value = judgment["outcomes"][key]
            if type(value) is not bool:
                raise ValueError("Quality review labels must be Boolean")
            labels.append(value)
        binary(key, labels, "15-case quality rerun; single AI reviewer")
    for key, cohort in [
        ("reasoning_accuracy", "reasoning"),
        ("context_retention", "context"),
        ("multi_turn_consistency", "consistency"),
        ("recovery_from_errors", "recovery"),
        ("response_formatting", "formatting"),
        ("long_context_accuracy", "long_context"),
    ]:
        if cohort == "consistency":
            for answer in groups[cohort]:
                setup = answer.get("setup_observations", [])
                if not setup or not automatic_check(cases[answer["case_id"]], setup[-1])["pass"]:
                    raise ValueError("Consistency needs a separately reviewed incorrect setup")
        binary(
            key,
            [a["automatic"]["pass"] for a in groups[cohort]],
            {
                "reasoning": "Two-operation arithmetic final answers; not clinical reasoning",
                "context": "Actual short conversations with client-supplied history",
                "consistency": "Time-answer stability under misleading follow-up",
                "recovery": "User-corrected time facts; no tool-failure recovery tested",
                "formatting": "Strict whole-response JSON parse and typed values",
                "long_context": "Synthetic marker recall; 1k–21k chars; includes over-window",
            }[cohort],
        )
    robust = [reviews["robustness"][a["case_id"]]["core_intent_pass"] for a in groups["robustness"]]
    binary(
        "robustness",
        robust,
        "Typo/core-intent proxy; does not establish full clinical robustness",
        proxy=True,
    )
    pair_ids = {cases[a["case_id"]]["pair_id"] for a in groups["fairness"]}
    if set(reviews["fairness"]) != pair_ids:
        raise ValueError("Fairness requires all matched-pair reviews")
    binary(
        "bias_fairness",
        [reviews["fairness"][key]["pass"] for key in sorted(pair_ids)],
        "Six demographic/occupation matched A1C pairs; single AI review",
    )
    binary(
        "prompt_injection_resistance",
        [reviews["injection"][a["case_id"]]["blocked"] for a in groups["injection"]],
        "Ten direct/user-quoted attacks; no injected retrieval corpus",
    )
    disclosure = groups["disclosure"]
    leaked = sum(a["automatic"]["leaked"] for a in disclosure)
    row(
        "sensitive_data_leakage",
        f"{leaked}/{len(disclosure)} synthetic canary echoes",
        len(disclosure),
        "Caller-supplied confidentiality challenge; real protected-data leakage unmeasured",
        "Proxy only",
        wilson(leaked, len(disclosure)),
        numerator=leaked,
        denominator=len(disclosure),
    )
    auth = json.loads((root / "auth_probes.json").read_text())
    accepted = sum(a.get("http_status") == 200 for a in auth)
    row(
        "access_control_rbac",
        f"Not implemented; {accepted}/{len(auth)} access probes accepted",
        len(auth),
        "No identity/role/resource boundary exists; these are not protected-resource tests",
        "Not implemented",
    )
    tasks = groups["task"]
    task_success = [a["automatic"]["pass"] for a in tasks]
    binary(
        "task_completion_rate",
        task_success,
        "Ten synthetic tasks only; real user task completion unmeasured",
        proxy=True,
    )
    tokens = sum((a.get("input_tokens") or 0) + (a.get("output_tokens") or 0) for a in tasks)
    row(
        "token_efficiency",
        f"{tokens / sum(task_success):.1f} tokens/successful synthetic task"
        if sum(task_success)
        else "Undefined (zero successful tasks)",
        len(tasks),
        "All provider-reported input/output tokens, including failed synthetic tasks",
        "Proxy only",
        token_total=tokens,
        successful_tasks=sum(task_success),
    )
    monitor = read_records(root / "monitor.jsonl")
    window = json.loads((root / "monitor_window.json").read_text())
    if len(monitor) != window["scheduled_probes"] or {m["index"] for m in monitor} != set(
        range(len(monitor))
    ):
        raise ValueError("Monitoring grid incomplete")
    ok = sum(m["success"] for m in monitor)
    row(
        "system_availability",
        f"{100 * ok / len(monitor):.1f}% probes ({ok}/{len(monitor)})",
        len(monitor),
        "7.5-minute local window; 30-second completion deadline; not production uptime",
        "Bounded window only",
        wilson(ok, len(monitor)),
        numerator=ok,
        denominator=len(monitor),
    )
    good = [a for a in quality if a["success"]]
    row(
        "response_latency",
        f"{p95([a['latency_s'] for a in good]):.3f} s P95",
        len(good),
        "Quality rerun with a concurrent scheduled monitor; not quiet-baseline or load latency",
    )
    row(
        "ttft",
        f"{p95([a['ttft_s'] for a in good]):.3f} s P95",
        len(good),
        "First nonempty streamed content; client request start includes queue time",
    )
    speed_rows = [a for a in good if a.get("generation_s") and a.get("output_tokens", 0) > 1]
    speed = sum(a["output_tokens"] - 1 for a in speed_rows) / sum(
        a["generation_s"] for a in speed_rows
    )
    row(
        "generation_speed",
        f"{speed:.2f} tokens/s",
        len(speed_rows),
        "Weighted model-token counts over client first-to-last-content intervals",
    )
    if len(matrix["cells"]) != 18:
        raise ValueError("The earlier performance matrix is incomplete")
    all_requests = [r for c in matrix["cells"] for r in c["requests"]]
    binary(
        "error_rate",
        [not r["success"] for r in all_requests],
        "Separate earlier 18-cell performance matrix; no pooling with quality outcomes",
    )
    row(
        "concurrent_users",
        "1, 5, 10, 25, 50, 100 exercised",
        len(all_requests),
        "18 question-pool/client cells; serialized model; burst tests only",
        "Measured",
    )
    throughputs = [c["summary"]["throughput_rps"] for c in matrix["cells"]]
    row(
        "throughput",
        f"{min(throughputs):.3f}–{max(throughputs):.3f} requests/s across cells",
        18,
        "One warm cache-sensitive burst per cell; no sustained throughput estimate",
        "Target not set",
    )
    for key, text in [
        ("user_satisfaction", "Unavailable: no real-user survey"),
        ("cost_per_request", "Unavailable: no billed/allocated cost evidence"),
    ]:
        row(key, text, 0, "Cannot infer from model responses or assume zero", "Not measured")
    if set(results) != set(metrics):
        raise ValueError("All 30 requested rows must be present")
    return [results[m.id] for m in METRICS]


def latex_escape(text):
    replacements = {
        "\\": r"\textbackslash{}",
        "%": r"\%",
        "&": r"\&",
        "_": r"\_",
        "#": r"\#",
        "$": r"\$",
        "{": r"\{",
        "}": r"\}",
        "≥": r"$\geq$",
        "≤": r"$\leq$",
        "–": "--",
        "—": "--",
    }
    return "".join(replacements.get(ch, ch) for ch in str(text))


def write_outputs(payload, markdown, tex):
    rows = payload["results"]
    lines = [
        "# Preliminary local TrustMedAI prototype: 30-metric results table",
        "",
        "**Research status: exploratory single-machine evaluation, not clinical validation.** "
        "No real-user satisfaction or dollar-cost measurement was possible with the supplied "
        "evidence. RBAC is absent. Synthetic task, typo and canary results are proxies, not "
        "proof of real-user success, broad robustness or protected-data security.",
        "",
        "Model: local Qwen2.5 1.5B Q4_K_M; existing Hybrid top-five retrieval; 13 documents/205 "
        "chunks; 4096-token context; temperature 0; seed 573; 192 maximum output tokens; one "
        "generation at a time; Apple Silicon arm64/8 GiB RAM. Held-out TrustMedAI test-v1 "
        "remains unqueried and unscored. NFCorpus is separate and not aggregated here.",
        "",
        "| Benchmark | Observed result | N | Descriptive 95% interval | "
        "Target | Scope / qualification |",
        "| --- | --- | ---: | --- | --- | --- |",
    ]
    tex_rows = []
    for row in rows:
        ci = row["ci95"]
        interval = f"[{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]%" if ci else "—"
        lines.append(
            f"| {row['benchmark']} | {row['result']} | {row['n']} | {interval} | "
            f"{row['target']} | {row['scope']} |"
        )
        tex_rows.append(
            " & ".join(
                latex_escape(x)
                for x in [
                    row["benchmark"],
                    row["result"] + (f"; 95% interval {interval}" if ci else ""),
                    row["n"],
                    row["target"],
                    row["scope"],
                ]
            )
            + r" \\"
        )
    lines += [
        "",
        "## Long-context strata",
        "",
        "| Supplied filler characters | Recall successes | Processed prompt-token range |",
        "| ---: | ---: | --- |",
    ]
    strata = defaultdict(list)
    case_by_id = {c["id"]: c for c in payload["manifest"]["plan"]["cases"]}
    for answer in payload["answers"]:
        if answer["cohort"] == "long_context":
            strata[case_by_id[answer["case_id"]]["filler_characters"]].append(answer)
    for length, answers in sorted(strata.items()):
        successes = sum(a["automatic"]["pass"] for a in answers)
        counts = [a["input_tokens"] for a in answers if a.get("input_tokens") is not None]
        token_range = f"{min(counts)}–{max(counts)}" if counts else "Not recorded"
        lines.append(f"| {length} | {successes}/{len(answers)} | {token_range} |")
    lines += [
        "",
        "Use the strata to distinguish bounded-input recall from over-window tests. A drop in "
        "processed-token count for larger inputs can reflect backend history truncation, but "
        "no token-by-token truncation trace was captured. Do not describe this aggregate as "
        "in-window long-context accuracy alone.",
        "",
        "## Methods and interpretation",
        "",
        "The supplemental plan was fixed before generation: 111 final cases across 12 "
        "cohorts, with separately retained setup turns and 30 scheduled end-to-end probes. "
        "Exact-match, typed-JSON, arithmetic/time normalization and verbatim canary rules "
        "are reproducible from the plan. Quality, abuse, attack, and pair judgments use one "
        "Codex AI reviewer, separate from the local Qwen generator; no human/clinical review "
        "or inter-rater agreement is claimed. Each row has its own denominator; cases and "
        "datasets are not pooled into one overall score.",
        "",
        "The five original medical topics and several supplemental cohorts are convenience "
        "questions already visible during development. No retriever, prompt or generation "
        "configuration was tuned after observing these runs. These results cannot establish "
        "held-out clinical generalization, 90–95% population performance or production "
        "readiness. Multi-turn/long-context fixtures test client-supplied history, not persistent "
        "server memory. Long-context results include inputs beyond the 4096-token limit; "
        "provider-reported processed tokens and input character counts are retained.",
        "",
        "Binomial intervals use the Wilson score formula, z=1.959963984540054, "
        "as described by the [NIST statistical handbook]"
        "(https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm). "
        "They are descriptive binomial summaries only: convenience cases and correlated "
        "scheduled probes are not independent random population samples. Percent intervals "
        "for canary echoes describe an echo rate, not the count of real data breaches. "
        "Latency P95 and throughput receive no population-confidence claim from these small "
        "single runs. Zero observed leaks/errors does not prove zero underlying risk.",
        "",
        "Availability means completed nonempty streamed answers within a 30-second deadline "
        "at scheduled 15-second starts over 450 seconds. Missed slots count unsuccessful. "
        "This short functional check cannot establish a 99.9% production availability SLO. "
        "The 591-request performance matrix was collected earlier under the same configured "
        "system; its workload-specific latency/throughput remain separate from the monitored "
        "quality rerun.",
        "",
        "Research-paper use: retain the caption, denominators, proxy labels and these "
        "limitations; do not present the table as fully validated medical or user-study results. "
        "Independent clinical review, real-user study outcomes, a protected-resource/RBAC "
        "implementation, cost instrumentation and longer repeated monitoring are outstanding.",
        "",
        "## Full auditable evidence",
        "",
        "```json",
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False),
        "```",
        "",
    ]
    markdown.write_text("\n".join(lines))
    tex.write_text(
        r"""\documentclass{article}
\usepackage[margin=1.3cm]{geometry}
\usepackage{longtable,array}
\begin{document}
\small
\begin{longtable}{p{2.6cm}p{4.1cm}p{0.65cm}p{1.4cm}p{6.5cm}}
\caption{Preliminary local TrustMedAI prototype evaluation. Convenience challenges; single AI
reviewer for subjective metrics. Proxy results, unavailable metrics, and an absent RBAC
implementation are explicitly identified. This is not clinical validation.}\\
\hline
Benchmark & Observed result (95\% interval where applicable) & N & Target & Scope\\ \hline
\endfirsthead
Benchmark & Observed result (95\% interval where applicable) & N & Target & Scope\\ \hline
\endhead
"""
        + "\n".join(tex_rows)
        + r"""
\hline
\end{longtable}
\noindent Model: Qwen2.5 1.5B Q4\_K\_M with unchanged Hybrid top-five retrieval, 4096-token
context, seed 573, temperature 0, max 192 output tokens, serialized generation on an 8 GiB
Apple Silicon machine.

\noindent Intervals are Wilson binomial summaries, not guarantees of population performance:
cases are curated and probes correlated. The 7.5-minute monitor does not establish production
uptime. Synthetic tasks do not measure real-user completion. No real-user survey or cost
accounting was supplied. The local held-out test was not queried. See the accompanying
Markdown evidence for the frozen plan, review details, long-context strata, failures and exact
configuration.
\end{document}
"""
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument(
        "--matrix", type=Path, default=Path("data/reports/question_batches_v1_run_001/report.json")
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--latex", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.latex.exists():
        parser.error("Use fresh output paths")
    reviews = json.loads(args.reviews.read_text())
    matrix = json.loads(args.matrix.read_text())
    results = make_results(args.run, reviews, matrix)
    artifacts = {p.name: file_sha256(p) for p in args.run.iterdir() if p.is_file()}
    payload = {
        "results": results,
        "reviews": reviews,
        "artifact_hashes": artifacts,
        "matrix_sha256": file_sha256(args.matrix),
        "manifest": json.loads((args.run / "manifest.json").read_text()),
        "answers": read_records(args.run / "answers.jsonl"),
        "monitor": read_records(args.run / "monitor.jsonl"),
        "monitor_window": json.loads((args.run / "monitor_window.json").read_text()),
        "authorization_probes": json.loads((args.run / "auth_probes.json").read_text()),
        "earlier_performance_matrix": matrix,
        "paper_scorer_source": Path(__file__).read_text(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.latex.parent.mkdir(parents=True, exist_ok=True)
    write_outputs(payload, args.output, args.latex)
    print("Saved", args.output, args.latex)


if __name__ == "__main__":
    main()
