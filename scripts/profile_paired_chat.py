"""Alternate matched clinical turns on two isolated loopback browser APIs."""

import argparse
import json
from pathlib import Path

from scripts.profile_browser_chat import SEQUENCES, measure


def run(ports, output, repetitions=3):
    if len(set(ports)) != 2 or repetitions < 1:
        raise ValueError("Use two distinct ports and at least one warm repetition")
    with output.open("x", encoding="utf-8") as handle:
        for rep in range(repetitions + 1):
            for sequence in ((1,),) if not rep else SEQUENCES:
                conversations = [None, None]
                for question in sequence:
                    if question in (6, 7):
                        continue
                    for side in (0, 1) if (rep + question) % 2 else (1, 0):
                        row, conversations[side] = measure(
                            ports[side], "/chat", question, conversations[side]
                        )
                        row.update(arm=("control", "candidate")[side], rep=rep)
                        handle.write(json.dumps(row) + "\n")
                        handle.flush()
                        print(rep, question, row["arm"], row["status"], flush=True)
                    # Never silently turn an intended follow-up into a fresh question.
                    if None in conversations:
                        break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ports", nargs=2, type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()
    run(args.ports, args.output, args.repetitions)


if __name__ == "__main__":
    main()
