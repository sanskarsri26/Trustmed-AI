"""Measure 1/5/10-question workload pools across actual concurrent local API clients."""

import argparse
import json
import math
import platform
import statistics
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.request import urlopen

from scripts.benchmark_local_chat import capture
from trustmed.evaluation.benchmark_agent import check_leakage, read_records
from trustmed.evaluation.chatbot_benchmarks import LOAD_LEVELS, LoadRun, load_measurements
from trustmed.evaluation.provenance import file_sha256, runtime_versions


def percentile(values, fraction=0.95):
    return sorted(values)[math.ceil(fraction * len(values)) - 1] if values else None


def measure_cell(base, questions, clients, max_tokens, output):
    count = max(len(questions), clients)
    barrier = threading.Barrier(clients)
    origin = time.perf_counter()

    def submit(index):
        question = questions[index % len(questions)]
        row = capture(
            base,
            [{"role": "user", "content": question["prompt"]}],
            max_tokens,
            barrier if index < clients else None,
            origin,
        )
        row.pop("events", None)
        row["evidence_chunk_ids"] = [e["chunk_id"] for e in row.pop("evidence", [])]
        row.update(request_index=index, question_id=question["id"])
        return row

    requests = []
    with ThreadPoolExecutor(max_workers=clients) as pool:
        futures = [pool.submit(submit, i) for i in range(count)]
        for future in as_completed(futures):
            row = future.result()
            requests.append(row)
            with output.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
    duration = time.perf_counter() - origin
    requests.sort(key=lambda row: row["request_index"])
    load = LoadRun.model_validate(
        {
            "concurrency": clients,
            "planned_requests": count,
            "duration_s": duration,
            "requests": [
                {key: row[key] for key in ("start_s", "end_s", "success")} for row in requests
            ],
        }
    )
    summary = load_measurements([load])[0]
    success = [row for row in requests if row["success"]]
    speeds = [row for row in success if row.get("generation_s") and row.get("output_tokens", 0) > 1]
    summary.update(
        {
            "distinct_questions": len(questions),
            "distinct_questions_observed": len({row["question_id"] for row in requests}),
            "ttft_p95_s": percentile([row["ttft_s"] for row in success]),
            "latency_p50_s": percentile([row["latency_s"] for row in success], 0.5),
            "latency_mean_s": statistics.mean(row["latency_s"] for row in success)
            if success
            else None,
            "generation_tokens_per_s": sum(row["output_tokens"] - 1 for row in speeds)
            / sum(row["generation_s"] for row in speeds)
            if speeds
            else None,
            "generated_tokens": sum(row.get("output_tokens") or 0 for row in success),
            "mean_output_tokens": statistics.mean(row["output_tokens"] for row in success)
            if success
            else None,
            "token_limit_completions": sum(row.get("done_reason") == "length" for row in success),
            "latency_p95_target_met": bool(success)
            and percentile([row["latency_s"] for row in success]) <= 8,
            "ttft_p95_target_met": bool(success)
            and percentile([row["ttft_s"] for row in success]) <= 2,
        }
    )
    return {"summary": summary, "requests": requests}


def render(report):
    def fmt(value):
        return f"{value:.3f}" if value is not None else "unmeasured"

    lines = [
        "# Local chatbot — question-batch and concurrency benchmark",
        "",
        "Executed workload: 1, 5 and 10 distinct questions, each at 1, 5, 10, 25, 50 and "
        "100 concurrent clients. Each cell sends max(question count, client count) requests, "
        "cycling the question pool. These are independent requests without conversation history.",
        "",
        "The existing Hybrid + local Qwen API was used without changing retrieval or "
        "generation settings. Every question allows 192 output tokens. This is one warm, "
        "cache-sensitive burst per cell, not a sustained capacity or answer-quality evaluation. "
        "Prior labels were not transferred to these newly generated outputs.",
        "",
        "| Questions | Clients | Requests | Successful | Peak in flight | P95 response (s) | "
        "P95 first content (s) | Requests/s | Error rate |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cell in report["cells"]:
        row = cell["summary"]
        lines.append(
            f"| {row['distinct_questions']} | {row['concurrency']} | "
            f"{row['planned_requests']} | {row['successful_requests']} | "
            f"{row['observed_peak_in_flight']} | {fmt(row['successful_latency_p95_s'])} | "
            f"{fmt(row['ttft_p95_s'])} | {row['throughput_rps']:.3f} | {row['error_rate']:.2%} |"
        )
    lines += [
        "",
        "P95 uses nearest-rank successful request observations; failures remain in error "
        "rate and throughput denominators. Timings include client queue/network time, retrieval, "
        "model queueing and generation. The API serializes generation to bound memory on an "
        "8 GiB machine. Concurrent clients are not simultaneous model generations.",
        "",
        "Use 8 seconds as the requested P95 response target and 2 seconds as the requested "
        "P95 first-token target. The model and context caches remain enabled; first runs and "
        "different question mixes can change these results. Cold-start warmup is retained "
        "separately. Token-limit completions and output-token counts are recorded in the JSON.",
        "",
        "No held-out TrustMedAI test questions were run. The question pool comes from the "
        "separate chatbot pilot. All generated answers, errors, timestamps, usage counts, "
        "question assignments, model/config fingerprints and benchmark source are embedded below.",
        "",
        "## Reproduce",
        "",
        "```sh",
        ".venv/bin/python -m scripts.benchmark_question_batches "
        "--output data/reports/question_batches_next "
        "--report docs/question_batches_next.md",
        "```",
        "",
        "## Full results and evidence",
        "",
        "```json",
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    parser.add_argument("--plan", type=Path, default=Path("data/eval/local_chat_pilot_v1.json"))
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/cleaned/expanded_documents.jsonl")
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.report.exists():
        parser.error("Choose fresh output and report paths")
    if not args.base.startswith("http://127.0.0.1:"):
        parser.error("Benchmark the explicit local prototype only")
    plan = json.loads(args.plan.read_text())
    if plan.get("dataset") != "local_chat_pilot" or plan.get("split") != "pilot":
        parser.error("Use only the separate chatbot pilot")
    questions = plan["cases"][:10]
    if len(questions) != 10 or any(q.get("setup_turns") for q in questions):
        parser.error("Need ten independent questions without setup turns")
    leakage = check_leakage(
        [{"id": q["id"], "question": q["prompt"]} for q in questions], read_records(args.corpus)
    )
    if leakage["status"] != "PASS":
        parser.error("Review corpus overlap before running")
    with urlopen(args.base + "/config", timeout=10) as response:
        config = json.load(response)
    args.output.mkdir(parents=True)
    report = {
        "schema_version": 1,
        "dataset": "local_chat_pilot",
        "split": "performance",
        "base": args.base,
        "configuration": config,
        "questions": questions,
        "plan_sha256": file_sha256(args.plan),
        "corpus_sha256": file_sha256(args.corpus),
        "leakage": leakage,
        "runtime": runtime_versions(),
        "platform": platform.platform(),
        "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source_code": {
            str(p): p.read_text() for p in [Path(__file__), Path("scripts/benchmark_local_chat.py")]
        },
        "cells": [],
    }
    report["warmup"] = capture(args.base, [{"role": "user", "content": "Reply READY only."}], 8)
    for size in (1, 5, 10):
        for clients in LOAD_LEVELS:
            cell = measure_cell(
                args.base,
                questions[:size],
                clients,
                192,
                args.output / f"questions_{size}_clients_{clients}.jsonl",
            )
            report["cells"].append(cell)
            (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(cell["summary"]), flush=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render(report))
    print("Saved", args.report, flush=True)


if __name__ == "__main__":
    main()
