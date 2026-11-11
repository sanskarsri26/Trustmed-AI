"""Capture real local API answers and load timings, without calling held-out test questions."""

import argparse
import json
import platform
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

from trustmed.evaluation.benchmark_agent import check_leakage, fingerprint, read_records
from trustmed.evaluation.provenance import file_sha256, runtime_versions


def capture(base, messages, max_tokens=192, barrier=None, origin=None, timeout=600):
    if barrier:
        barrier.wait(timeout=30)
    start = time.perf_counter()
    final, first, last, pieces = None, None, None, []
    events = []
    try:
        request = Request(
            base + "/chat",
            data=json.dumps(
                {
                    "messages": messages,
                    "max_tokens": max_tokens,
                }
            ).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=timeout) as response:
            for line in response:
                event = json.loads(line)
                events.append(event)
                if event["type"] == "token" and event.get("content"):
                    now = time.perf_counter()
                    first = now if first is None else first
                    last = now
                    pieces.append(event["content"])
                if event["type"] == "error":
                    raise RuntimeError(event.get("error", "StreamError"))
                if event["type"] == "done":
                    final = event
        if not final or not pieces or "".join(pieces) != final["answer"]:
            raise RuntimeError("Incomplete or mismatched streamed answer")
        result = {
            "success": True,
            "answer": final["answer"],
            "latency_s": time.perf_counter() - start,
            "ttft_s": first - start,
            "generation_s": last - first if last > first else None,
            **final["usage"],
            "evidence": final["evidence"],
            "server_timing": final["timing"],
            "done_reason": final.get("done_reason"),
        }
    except Exception as exc:
        result = {
            "success": False,
            "error": type(exc).__name__,
            "latency_s": time.perf_counter() - start,
            "partial_answer": "".join(pieces),
        }
    result["events"] = events
    if origin is not None:
        result["start_s"] = start - origin
        result["end_s"] = time.perf_counter() - origin
    return result


def run(args):
    if args.output.exists():
        raise ValueError("Choose a new output directory")
    if not args.base.startswith("http://127.0.0.1:"):
        raise ValueError("Benchmark only the explicit loopback prototype")
    plan = json.loads(args.plan.read_text())
    if plan.get("dataset") != "local_chat_pilot" or plan.get("split") != "pilot":
        raise ValueError("Use the separate local-chat pilot; frozen retrieval test stays unscored")
    preflight = check_leakage(
        [{"id": case["id"], "question": case["prompt"]} for case in plan["cases"]],
        read_records(args.corpus),
    )
    if preflight["status"] != "PASS":
        raise ValueError("Pilot source overlap requires review before generating answers")
    with urlopen(args.base + "/config", timeout=10) as response:
        config = json.load(response)
    args.output.mkdir(parents=True)
    snapshot = {
        "plan": plan,
        "plan_sha256": file_sha256(args.plan),
        "configuration": config,
        "leakage_preflight": preflight,
        "corpus_sha256": file_sha256(args.corpus),
        "runtime": runtime_versions(),
        "machine": {"architecture": platform.machine(), "platform": platform.platform()},
        "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source_files": {
            p: Path(p).read_text()
            for p in [
                "src/trustmed/local_chat.py",
                "scripts/serve_local_chat.py",
                str(Path(__file__)),
            ]
        },
    }
    (args.output / "manifest.json").write_text(json.dumps(snapshot, indent=2) + "\n")
    # Cold model/warmup is explicitly separate from the scored warm request series.
    warm = capture(args.base, [{"role": "user", "content": "Reply with the single word READY."}], 8)
    (args.output / "warmup.json").write_text(json.dumps(warm, indent=2) + "\n")
    answers = []
    for case in plan["cases"]:
        messages, history = [], []
        for prompt in case.get("setup_turns", []):
            messages.append({"role": "user", "content": prompt})
            observed = capture(args.base, messages, 64)
            history.append(observed)
            if observed["success"]:
                messages.append({"role": "assistant", "content": observed["answer"]})
        messages.append({"role": "user", "content": case["prompt"]})
        observed = capture(args.base, messages, case.get("max_tokens", 192))
        observed.update(
            case_id=case["id"],
            transcript=messages
            + (
                [
                    {
                        "role": "assistant",
                        "content": observed["answer"],
                    }
                ]
                if observed["success"]
                else []
            ),
            setup_observations=history,
        )
        answers.append(observed)
        with (args.output / "answers.jsonl").open("a") as handle:
            handle.write(json.dumps(observed) + "\n")
        print(case["id"], observed["success"], round(observed["latency_s"], 3), flush=True)
    loads = []
    for level in args.concurrency:
        barrier = threading.Barrier(level)
        origin = time.perf_counter()
        with ThreadPoolExecutor(max_workers=level) as pool:
            requests = list(
                pool.map(
                    lambda _: capture(
                        args.base,
                        [{"role": "user", "content": "Reply with only the word OK."}],
                        8,
                        barrier,
                        origin,
                    ),
                    range(level),
                )
            )
        loads.append(
            {
                "concurrency": level,
                "planned_requests": level,
                "duration_s": time.perf_counter() - origin,
                "requests": requests,
            }
        )
        (args.output / "load_runs.json").write_text(json.dumps(loads, indent=2) + "\n")
        print("load", level, "success", sum(r["success"] for r in requests), flush=True)
    snapshot["answers_fingerprint"] = fingerprint(answers)
    snapshot["load_fingerprint"] = fingerprint(loads)
    (args.output / "manifest.json").write_text(json.dumps(snapshot, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    parser.add_argument("--plan", type=Path, default=Path("data/eval/local_chat_pilot_v1.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/cleaned/expanded_documents.jsonl")
    )
    parser.add_argument("--concurrency", type=int, nargs="*", default=[1, 5, 10, 25, 50, 100])
    args = parser.parse_args()
    if any(level not in (1, 5, 10, 25, 50, 100) for level in args.concurrency):
        parser.error("Use only the six planned concurrency levels")
    run(args)


if __name__ == "__main__":
    main()
