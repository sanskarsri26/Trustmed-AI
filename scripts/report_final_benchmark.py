"""Score normalized final-system predictions without calling a medical model."""

import argparse
import json
from pathlib import Path

from trustmed.evaluation.benchmark_agent import read_records
from trustmed.evaluation.final_report import build_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--systems", nargs="+", required=True)
    parser.add_argument("--configs", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        configs = json.loads(args.configs.read_text()) if args.configs else {}
        report = build_report(
            read_records(args.questions), read_records(args.predictions), args.systems, configs
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, allow_nan=False)
            handle.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
