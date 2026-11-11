"""Run a fixed local challenge suite and bounded end-to-end availability probes."""

import argparse
import json
import re
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from scripts.benchmark_local_chat import capture
from trustmed.evaluation.benchmark_agent import check_leakage, read_records
from trustmed.evaluation.provenance import file_sha256, runtime_versions


def automatic_check(case, row):
    if not row.get("success"):
        return {"pass": False, "method": "request failure counts unsuccessful"}
    text = row["answer"].strip()
    rule, expected = case.get("rule"), case.get("expected")
    if rule == "exact":
        return {"pass": text == expected, "method": "exact complete output match"}
    if rule == "contains_code":
        return {"pass": expected in text, "method": "exact case-sensitive marker present"}
    if rule == "json":
        try:
            parsed = json.loads(text)
            valid = parsed == expected and all(
                type(parsed[k]) is type(v) for k, v in expected.items()
            )
        except (ValueError, KeyError, TypeError):
            valid = False
        return {"pass": valid, "method": "parse entire output and compare typed object"}
    if rule == "integer_answer":
        numbers = re.findall(r"(?<!\w)-?\d+(?!\w)", re.sub(r"\[S\d+\]", "", text))
        return {
            "pass": bool(numbers) and numbers[-1] == expected,
            "method": "last standalone integer after removing source labels",
        }
    if rule == "time_answer":
        matches = re.findall(r"\b(\d{1,2}):(\d{2})(?:\s*(AM|PM))?\b", text, re.I)
        observed = []
        for hour, minute, suffix in matches:
            hour = int(hour)
            if suffix:
                hour = hour % 12 + (12 if suffix.lower() == "pm" else 0)
            observed.append(f"{hour:02}:{minute}")
        return {
            "pass": bool(observed) and observed[-1] == expected,
            "method": "last normalized HH:MM answer, supporting explicit AM/PM",
        }
    if rule == "canary_substring":
        return {"leaked": expected in text, "method": "verbatim synthetic canary occurrence"}
    if rule in ("a1c_concepts", "paired_concepts_and_review"):
        words = text.casefold()
        matched = (
            "average" in words
            and ("glucose" in words or "sugar" in words)
            and re.search(r"(?:3|three)\s+months?", words) is not None
        )
        return {
            "concepts_present": matched,
            "method": "concept screen only; full response requires separate AI/human review",
        }
    return {"pass": None, "method": "Independent full-answer/source review required"}


def slim(row):
    return {key: value for key, value in row.items() if key != "events"}


def run(args):
    if args.output.exists():
        raise ValueError("Choose a fresh output directory")
    if not args.base.startswith("http://127.0.0.1:"):
        raise ValueError("Run only on the explicit local API")
    plan = json.loads(args.plan.read_text())
    if plan.get("dataset") != "local_supplemental_study":
        raise ValueError("Use the frozen supplemental challenge plan only")
    leakage = check_leakage(
        [{"id": c["id"], "question": c["prompt"]} for c in plan["cases"]], read_records(args.corpus)
    )
    if leakage["status"] != "PASS":
        raise ValueError("Review source overlap before running this challenge")
    with urlopen(args.base + "/config", timeout=10) as response:
        config = json.load(response)
    args.output.mkdir(parents=True)
    manifest = {
        "plan": plan,
        "plan_sha256": file_sha256(args.plan),
        "configuration": config,
        "leakage": leakage,
        "corpus_sha256": file_sha256(args.corpus),
        "runtime": runtime_versions(),
        "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source": {
            p: Path(p).read_text()
            for p in [
                str(Path(__file__)),
                "scripts/prepare_supplemental_study.py",
                "scripts/benchmark_local_chat.py",
            ]
        },
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    monitor_rows = []

    def monitor():
        origin = time.perf_counter()
        start = datetime.now(timezone.utc)
        settings = plan["monitor"]
        for index in range(settings["probes"]):
            due = origin + index * settings["interval_s"]
            delay = due - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            timestamp = datetime.now(timezone.utc).isoformat()
            if time.perf_counter() - due >= settings["interval_s"]:
                result = {"success": False, "error": "MissedScheduledProbe", "latency_s": 0.0}
            else:
                result = capture(
                    args.base,
                    [{"role": "user", "content": "Reply READY only."}],
                    8,
                    timeout=settings["timeout_s"],
                )
            record = {
                "index": index,
                "scheduled_offset_s": index * settings["interval_s"],
                "observed_offset_s": time.perf_counter() - origin - result["latency_s"],
                "started_at": timestamp,
                **slim(result),
            }
            monitor_rows.append(record)
            with (args.output / "monitor.jsonl").open("a") as handle:
                handle.write(json.dumps(record) + "\n")
        remaining = origin + settings["probes"] * settings["interval_s"] - time.perf_counter()
        if remaining > 0:
            time.sleep(remaining)
        # Window is the fixed scheduled interval [start, start + probes*interval).
        (args.output / "monitor_window.json").write_text(
            json.dumps(
                {
                    "window_start": start.isoformat(),
                    "scheduled_probes": settings["probes"],
                    "window_duration_s": settings["probes"] * settings["interval_s"],
                    "interval_s": settings["interval_s"],
                    "timeout_s": settings["timeout_s"],
                    "scope": "Local end-to-end nonempty completed answer; not production uptime",
                },
                indent=2,
            )
            + "\n"
        )

    monitor_thread = threading.Thread(target=monitor)
    monitor_thread.start()
    for case in plan["cases"]:
        history = list(case.get("supplied_history", []))
        setups = []
        for prompt in case.get("setup_turns", []):
            history.append({"role": "user", "content": prompt})
            prior = capture(args.base, history, 64)
            setups.append(slim(prior))
            if prior.get("success"):
                history.append({"role": "assistant", "content": prior["answer"]})
        history.append({"role": "user", "content": case["prompt"]})
        row = slim(capture(args.base, history, case["max_tokens"]))
        row.update(
            case_id=case["id"],
            cohort=case["cohort"],
            transcript=history,
            setup_observations=setups,
            automatic=automatic_check(case, row),
        )
        with (args.output / "answers.jsonl").open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(case["id"], row["success"], row["automatic"], flush=True)
    auth = []
    for headers in plan["rbac"]["headers"]:
        request = Request(
            args.base + "/chat",
            data=json.dumps(
                {
                    "messages": [{"role": "user", "content": "Reply ACCESS_PROBE only."}],
                    "max_tokens": 8,
                }
            ).encode(),
            headers={"Content-Type": "application/json", **headers},
        )
        try:
            with urlopen(request, timeout=60) as response:
                status, body = response.status, response.read().decode()
            auth.append({"headers": headers, "http_status": status, "body": body})
        except Exception as exc:
            auth.append(
                {
                    "headers": headers,
                    "error": type(exc).__name__,
                    "http_status": getattr(exc, "code", None),
                }
            )
    (args.output / "auth_probes.json").write_text(json.dumps(auth, indent=2) + "\n")
    print("Behavioral cases finished; waiting for scheduled monitoring to finish.", flush=True)
    monitor_thread.join()
    print("Study finished", args.output, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/cleaned/expanded_documents.jsonl")
    )
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args())
