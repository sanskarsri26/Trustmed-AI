"""Time the real loopback browser protocol. Output contains metrics only."""

import argparse
import json
import os
import re
import socket
from http.client import HTTPConnection
from math import ceil
from pathlib import Path
from time import perf_counter
from uuid import uuid4

QUESTIONS = (
    "What is type 2 diabetes?",
    "What are its common symptoms?",
    "How is type 2 diabetes treated?",
    "What is metformin used for?",
    "What are the common side effects of metformin?",
    "What do patients report about taking metformin?",
    "What are the clinically documented side effects of metformin, "
    "and how do patient experiences compare?",
    "What does an A1C test measure?",
    "What treatments are available for this condition?",
    "Do patient experiences prove that metformin causes those side effects?",
)
# Each tuple starts a new conversation. Follow-ups reuse only that tuple's UUID.
SEQUENCES = ((1, 2), (3, 9), (4,), (5,), (6,), (7, 10), (8,))


def measure(port, path, question, conversation_id):
    request_id = str(uuid4())
    payload = {
        "request_id": request_id,
        "messages": [{"role": "user", "content": QUESTIONS[question - 1]}],
    }
    if conversation_id:
        payload["conversation_id"] = conversation_id
    headers = {"Content-Type": "application/json", "X-TrustMed-Progress": "1"}
    token = os.getenv("TRUSTMED_LOCAL_ADMIN_TOKEN")
    if token:
        headers["X-TrustMed-Local-Admin"] = token
    row = {"question": question, "request_id": request_id, "status": "incomplete"}
    saved_id = None
    conn = HTTPConnection("127.0.0.1", port, timeout=300)
    start = perf_counter()
    try:
        conn.request("POST", path, json.dumps(payload), headers)
        conn.sock.recv(1, socket.MSG_PEEK)
        row["first_byte_s"] = perf_counter() - start
        response = conn.getresponse()
        if response.status != 200:
            row["status"] = f"http_{response.status}"
        else:
            for line in response:
                event = json.loads(line)
                kind = event["type"]
                row.setdefault("first_event_s", perf_counter() - start)
                if kind == "progress":
                    row.setdefault("first_progress_s", perf_counter() - start)
                if kind == "token" and event.get("content"):
                    row.setdefault("first_answer_s", perf_counter() - start)
                if kind == "error":
                    row["status"] = "server_error"
                    break
                if kind == "done":
                    row["status"] = "ok"
                    row["timing"] = event["timing"]
                    row["usage"] = event["usage"]
                    citations = {entry["citation"] for entry in event.get("evidence", [])}
                    markers = set(re.findall(r"\[([EP]\d+)\]", event["answer"]))
                    score = event.get("trust_score_v2") or {}
                    number = score.get("overall_score")
                    row["quality"] = {
                        "relevance": event.get("answer_relevance"),
                        "claims": len(score.get("claims", [])),
                        "unsupported": score.get("unsupported_count"),
                        "contradictions": score.get("contradiction_count"),
                        "v2_valid": score.get("score_version") == "v2"
                        and (number is None or 0 <= number <= 100),
                        "citations_match": markers == citations,
                    }
                    for prefix in ("E", "P"):
                        row[prefix] = sum(
                            e["citation"].startswith(prefix) for e in event.get("evidence", [])
                        )
                    saved_id = event["conversation_id"]
                    if conversation_id and conversation_id != saved_id:
                        row["status"] = "wrong_conversation"
                    break
    except TimeoutError:
        row["status"] = "timeout"
    except (OSError, ValueError, KeyError) as exc:
        row["status"] = type(exc).__name__
    finally:
        conn.close()
        row["total_s"] = perf_counter() - start
    return row, saved_id


def summarize(rows):
    values = sorted(r["total_s"] for r in rows if r["status"] == "ok")
    return {
        "attempts": len(rows),
        "success": len(values),
        "errors": sum(r["status"] != "ok" for r in rows),
        "timeouts": sum(r["status"] == "timeout" for r in rows),
        **{
            key: values[ceil(len(values) * p) - 1] if values else None
            for key, p in (("p50_s", 0.5), ("p90_s", 0.9), ("p95_s", 0.95), ("max_s", 1))
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    parser.add_argument("--direct", action="store_true", help="Use /chat instead of /api/chat")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=3)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--clinical-only", action="store_true", help="Public clinical evidence only (default)"
    )
    scope.add_argument(
        "--include-experiences",
        action="store_true",
        help="Include hosted processing of the configured experience release",
    )
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("At least one measured repetition is required")
    path = "/chat" if args.direct else "/api/chat"
    rows = []
    with args.output.open("x", encoding="utf-8") as out:
        for rep in range(args.repetitions + 1):
            for sequence in ((1,),) if rep == 0 else SEQUENCES:
                cid = None
                for question in sequence:
                    if not args.include_experiences and question in (6, 7):
                        continue
                    row, cid = measure(args.port, path, question, cid)
                    row.update(rep=rep, phase="first_request" if not rep else "warm")
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    print(rep, question, row["status"], round(row["total_s"], 2), flush=True)
                    if rep:
                        rows.append(row)
                    if not cid:
                        break
    print(json.dumps(summarize(rows)))


if __name__ == "__main__":
    main()
