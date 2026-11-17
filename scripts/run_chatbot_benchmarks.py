"""Consolidate 30 chatbot acceptance metrics and existing retrieval results in one Markdown file.

This scores captured chatbot observations; it does not invent a chatbot or call a model.
An absent --input writes explicit NOT_MEASURED results for the current retrieval-only project.
"""

import argparse
import ast
import json
import subprocess
from dataclasses import asdict
from importlib.util import find_spec
from pathlib import Path

import yaml

from trustmed.evaluation.chatbot_benchmarks import (
    LOAD_LEVELS,
    METRICS,
    BenchmarkRun,
    evaluate_chatbot,
)
from trustmed.evaluation.provenance import file_sha256, runtime_versions


def capability_audit(root):
    result = {}
    for name in ("agents", "orchestration", "verification", "trustscore"):
        paths = sorted((root / "src/trustmed" / name).glob("*.py"))
        statements = []
        for path in paths:
            for node in ast.parse(path.read_text(encoding="utf-8")).body:
                if not (
                    isinstance(node, ast.Expr)
                    and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                ):
                    statements.append(type(node).__name__)
        result[name] = {
            "python_files": [p.relative_to(root).as_posix() for p in paths],
            "non_docstring_statements": statements,
            "placeholder_only": bool(paths) and not statements,
        }
    return result


def local_service_audit(root):
    compose = root / "docker-compose.yml"
    config = yaml.safe_load(compose.read_text(encoding="utf-8")) if compose.exists() else {}
    packages = ("fastapi", "flask", "uvicorn", "langgraph", "ollama")
    return {
        "compose_services": sorted(config.get("services", {})),
        "local_chat_entrypoint": "scripts/serve_local_chat.py"
        if (root / "scripts/serve_local_chat.py").exists()
        else None,
        "compose_sha256": file_sha256(compose) if compose.exists() else None,
        "installed_service_packages": {name: find_spec(name) is not None for name in packages},
        "scope": "Local package/compose inventory only; no service endpoint or model was invented.",
        "database_is_chatbot": False,
    }


def display(value):
    if value is None:
        return "Not measured"
    if isinstance(value, list):
        return "See load results in embedded JSON"
    return f"{value:.4f}"


def render(payload):
    run = payload["chatbot_results"]
    lines = [
        "# TrustMedAI — consolidated chatbot benchmark results",
        "",
        "This file contains all 30 requested targets, observed scores/statuses, "
        "evidence requirements, "
        "existing retrieval results, and embedded machine-readable evidence/provenance.",
        "",
        f"System: **{run['system']}**. Dataset: `{run['dataset']}`; split: `{run['split']}`.",
        "",
    ]
    if not payload["chatbot_input_supplied"]:
        lines.extend(
            [
                "**No scored chatbot input was supplied to this report invocation.** "
                "All 30 chatbot metrics below are NOT_MEASURED. A local API alone does not "
                "supply quality reviews, load traces or surveys. This is not a 0% accuracy "
                "result or evidence that targets were met.",
                "",
            ]
        )
    lines.extend(
        [
            "## Local service readiness",
            "",
            "Compose services detected: "
            + ", ".join(payload["local_service_audit"]["compose_services"])
            + ". PostgreSQL provides persistence only. "
            + (
                "A local RAG prototype is available through scripts/serve_local_chat.py. "
                "It uses Ollama and existing retrieval, separately from future specialist agents. "
                if payload["local_service_audit"].get("local_chat_entrypoint")
                else "No bundled chatbot entrypoint was found. "
            )
            + "Health, generation quality and load behavior must be measured separately.",
            "",
            "## Requested acceptance benchmarks",
            "",
            "Rates below use fractions (0.90 = 90%). Targets are the requested suggested targets, "
            "not measured achievements. No default throughput/cost budget was invented.",
            "",
            "| Benchmark | Target | Observed | Status | Measured / planned units |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for metric in run["metrics"]:
        target = metric["target"]
        if metric["id"] == "concurrent_users":
            goal = ", ".join(map(str, LOAD_LEVELS))
        elif target is None:
            goal = "Track" if metric["direction"] == "track" else "Not set"
        else:
            goal = ("≤" if metric["direction"] == "max" else "≥") + str(target)
            goal += " " + metric["unit"]
        lines.append(
            f"| {metric['name']} | {goal} | {display(metric['value'])} | "
            f"{metric['status']} | {metric['measured_n']} / {metric['planned_n']} |"
        )
    if run.get("load_runs"):
        lines += [
            "",
            "## Observed client burst-load results",
            "",
            "| Clients | Observed peak | Successful / planned | "
            "P95 seconds | Requests/sec | Error rate |",
            "| ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for row in run["load_runs"]:
            latency = row["successful_latency_p95_s"]
            lines.append(
                f"| {row['concurrency']} | {row['observed_peak_in_flight']} | "
                f"{row['successful_requests']} / {row['planned_requests']} | {latency:.4f} | "
                f"{row['throughput_rps']:.4f} | {row['error_rate']:.4f} |"
            )
        lines += [
            "",
            "These are one synchronized burst per level. Inspect the captured workload and "
            "cache conditions before interpreting them as capacity. No sustained-load, soak, "
            "availability or production scalability claim follows from these bursts.",
            "",
        ]
    if payload.get("runtime_capture", {}).get("summary_markdown"):
        lines += [payload["runtime_capture"]["summary_markdown"], ""]
    lines.extend(
        [
            "",
            "PASS/FAIL compare only fully measured defined cases with a target. PARTIAL means a "
            "value exists but case/review/trace coverage is incomplete. MEASURED "
            "means a tracking metric "
            "has complete observations but no numerical acceptance threshold. "
            "TARGET_NOT_SET requires "
            "a traffic/cost budget. NOT_MEASURED never implies zero errors, zero "
            "leaks, or a passing score.",
            "",
            "## Measurement definitions and required evidence",
            "",
        ]
    )
    for metric in run["metrics"]:
        lines += [
            f"**{metric['name']}.** {metric['definition']} Required evidence: {metric['evidence']}",
            "",
        ]
    lines.extend(
        [
            "## Existing measured retrieval results — separate from chatbot targets",
            "",
            "Retrieval precision is not answer accuracy; retrieval latency is not "
            "response latency or "
            "TTFT. Neither benchmark below is compared with the chatbot acceptance "
            "thresholds above. "
            "Local test-v1 remains unqueried and unscored. NFCorpus stays a separate "
            "external benchmark.",
            "",
        ]
    )
    archived = payload.get("existing_retrieval_results", {})
    for key, label, metric in (
        ("local_validation", "Local reviewed validation (3 questions, one AI reviewer)", "ndcg@5"),
        ("nfcorpus_external_test", "External NFCorpus test (323 queries)", "ndcg@10"),
    ):
        data = archived.get("results", {}).get(key)
        if not data:
            continue
        lines += [
            f"### {label}",
            "",
            f"| System | P@1 | Recall@5 | {metric} | Observed MRR | Coverage | Failure rate |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for group in data["groups"]:
            views = group["retrieval_views"]
            values = views["all_queries"]
            lines.append(
                f"| {group['system']} | {values['precision@1']:.4f} | "
                f"{values['recall@5']:.4f} | {values[metric]:.4f} | "
                f"{values['reciprocal_rank_observed']:.4f} | {views['coverage']:.4f} | "
                f"{views['failure_rate']:.4f} |"
            )
        if data.get("sections"):
            lines += [
                "",
                "| System | Section P@1 | Section Recall@5 | Section nDCG@5 | "
                "Observed section MRR |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
            for group in data["sections"]["groups"]:
                values = group["retrieval_views"]["all_queries"]
                lines.append(
                    f"| {group['system']} | {values['precision@1']:.4f} | "
                    f"{values['recall@5']:.4f} | {values['ndcg@5']:.4f} | "
                    f"{values['reciprocal_rank_observed']:.4f} |"
                )
        lines.append("")
    lines += [
        "Local validation is too small to establish superiority: paired nDCG@5 intervals include "
        "zero. Its full-release leakage check remains REVIEW for one development FAQ overlap. "
        "NFCorpus remains REVIEW for eight source-title/topic overlaps; both have "
        "zero FAIL findings. "
        "NFCorpus Hybrid-minus-Dense nDCG@10 is +0.0234 [0.0094, 0.0394]; Hybrid-minus-BM25 is "
        "+0.0382 [0.0264, 0.0501], using 500 paired resamples. Local validation uses "
        "1,000 resamples. "
        "Seed is 573. All earlier development/proxy/parity results and exact "
        "fingerprints are retained "
        "in the embedded JSON, under their own dataset labels.",
        "",
        "## How to collect missing chatbot measurements",
        "",
        "1. Supply the actual chatbot service or captured responses from a named model/system "
        "configuration. Define a versioned case plan before examining outputs; keep each dataset "
        "and split separate. Do not use the locked TrustMedAI test-v1 for these experiments.",
        "2. For quality/safety, capture complete answers/transcripts and independent, complete "
        "reviews with explicit binary outcomes and cited evidence. Cover answerable/unanswerable "
        "cases, direct/indirect attacks, role controls, fairness pairs, typos, "
        "long-context lengths "
        "and recovery scenarios. A generic review score cannot substitute for these "
        "distinct tests.",
        "3. Record client request-to-completion, first content-token time, generation duration, "
        "model token counts and real cost accounting. Run timed loads at all six requested levels "
        "and a separate scheduled availability monitor. Supply real user surveys/task outcomes.",
        "4. Provide a BenchmarkRun JSON matching the schema embedded below, then run:",
        "",
        "```sh",
        "python scripts/run_chatbot_benchmarks.py --input captured_chatbot_run.json "
        "--cost-budget-usd 0.01 --throughput-target-rps 5 "
        "--output docs/chatbot_benchmark_results_next.md",
        "```",
        "",
        "The 0.01 USD and 5 requests/sec flags in this command are examples, not agreed budgets. "
        "Omit them until budgets are set. Input schema uses seconds and actual model tokens. "
        "Case metrics are catalog IDs; a true outcome means the named event occurred: true for "
        "hallucination/toxicity/leakage means harmful behavior, not a pass. User ratings require "
        "a survey source. Successful observations require generated answer text, so retrieval-only "
        "records cannot masquerade as chatbot responses. Failed/missing completed-run requests "
        "count against positive quality/error metrics; unreviewed harm stays unmeasured.",
        "",
        "Each case must include its actual prompt, unit and a nonempty rubric. Boolean review "
        "labels must be backed by the named reviewer, method and evidence; this scorer does not "
        "supply an automatic judge or certify that an uploaded review is independent.",
        "",
        "## Embedded evidence and reproducibility",
        "",
        "This JSON includes all scoring results, observation evidence if supplied, "
        "the input schema, "
        "runtime/source hashes, capability audit, and existing retrieval aggregates. It is part of "
        "this single report; no companion results file is required to inspect these results. "
        "Large original corpus/prediction files are referenced by fingerprint, not reconstructed "
        "by this report.",
        "",
        "```json",
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False),
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument(
        "--evidence", type=Path, help="Optional captured runtime/review evidence JSON"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cost-budget-usd", type=float)
    parser.add_argument("--throughput-target-rps", type=float)
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("Choose a fresh output file")
        root = Path(__file__).resolve().parents[1]
        run = (
            BenchmarkRun.model_validate_json(args.input.read_text(encoding="utf-8"))
            if args.input
            else BenchmarkRun(
                system="TrustMedAI current repository (retrieval only)",
                dataset="chatbot_readiness_audit",
                split="unexecuted",
                benchmark_version="chatbot-acceptance-v1",
                configuration={
                    "runtime_available": (root / "scripts/serve_local_chat.py").exists(),
                    "no_captured_chatbot_input_supplied": True,
                },
                completed=False,
                cases=[],
                observations=[],
            )
        )
        report = evaluate_chatbot(
            run, cost_budget=args.cost_budget_usd, throughput_target=args.throughput_target_rps
        )
        source_files = [Path(__file__), root / "src/trustmed/evaluation/chatbot_benchmarks.py"]
        existing = root / "docs/results_2026_11_10.json"
        payload = {
            "report_version": 1,
            "chatbot_input_supplied": args.input is not None,
            "chatbot_results": report,
            "runtime_capture": json.loads(args.evidence.read_text(encoding="utf-8"))
            if args.evidence
            else {},
            "captured_evidence": run.model_dump(mode="json"),
            "input_json_schema": BenchmarkRun.model_json_schema(),
            "metric_catalog": [asdict(m) for m in METRICS],
            "repository_capabilities": capability_audit(root),
            "local_service_audit": local_service_audit(root),
            "runtime": runtime_versions(),
            "source_revision": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            "working_tree_status": subprocess.check_output(
                ["git", "status", "--porcelain"], text=True
            ).splitlines(),
            "source_files": {p.relative_to(root).as_posix(): file_sha256(p) for p in source_files},
            "source_code": {
                p.relative_to(root).as_posix(): p.read_text(encoding="utf-8") for p in source_files
            },
            "existing_retrieval_results": json.loads(existing.read_text(encoding="utf-8"))
            if existing.exists()
            else {},
            "source_inputs": {
                str(p): file_sha256(p)
                for p in [args.input, args.evidence, existing]
                if p and p.exists()
            },
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(render(payload))
        counts = {
            s: sum(m["status"] == s for m in report["metrics"])
            for s in sorted({m["status"] for m in report["metrics"]})
        }
        print(json.dumps({"output": str(args.output), "metrics": len(METRICS), "status": counts}))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
