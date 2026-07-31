#!/usr/bin/env python3
"""Extract steady training step durations from text logs and summarize them."""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from pathlib import Path
from typing import Iterable


DEFAULT_PATTERN = (
    r"(?i)(?:delta[_ ]?time|step[_ ]?time|iteration[_ ]?time|iter[_ ]?time)"
    r"\s*[:=]\s*(?P<value>[0-9]+(?:\.[0-9]+)?)\s*(?P<unit>ms|s)?"
)


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def iter_matches(paths: Iterable[Path], pattern: re.Pattern[str], default_unit: str) -> list[dict[str, object]]:
    matches: list[dict[str, object]] = []
    for path in paths:
        for line_number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            match = pattern.search(line)
            if not match:
                continue
            value = float(match.group("value"))
            unit = (match.groupdict().get("unit") or default_unit).lower()
            seconds = value / 1000.0 if unit == "ms" else value
            matches.append(
                {
                    "path": str(path),
                    "line": line_number,
                    "seconds": seconds,
                }
            )
    return matches


def summarize(values: list[float], global_batch: float | None) -> dict[str, float | int]:
    result: dict[str, float | int] = {
        "count": len(values),
        "mean_seconds": statistics.fmean(values),
        "median_seconds": statistics.median(values),
        "stdev_seconds": statistics.pstdev(values),
        "p90_seconds": percentile(values, 0.90),
        "min_seconds": min(values),
        "max_seconds": max(values),
    }
    if global_batch is not None:
        result["samples_per_second"] = global_batch / float(result["mean_seconds"])
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--regex", default=DEFAULT_PATTERN, help="regex with named value and optional unit groups")
    parser.add_argument("--default-unit", choices=["s", "ms"], default="s")
    parser.add_argument("--skip-first", type=int, default=0, help="discard this many matched durations")
    parser.add_argument("--take", type=int, help="keep at most this many matches after skipping")
    parser.add_argument("--global-batch", type=float)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--show-samples", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.skip_first < 0 or (args.take is not None and args.take < 1):
        raise SystemExit("--skip-first must be non-negative and --take must be positive")
    if args.global_batch is not None and args.global_batch <= 0:
        raise SystemExit("--global-batch must be a positive number")
    missing = [str(path) for path in args.logs if not path.is_file()]
    if missing:
        raise SystemExit("missing log files: " + ", ".join(missing))
    try:
        pattern = re.compile(args.regex)
    except re.error as exc:
        raise SystemExit(f"invalid regex: {exc}") from exc
    if "value" not in pattern.groupindex:
        raise SystemExit("--regex must define a named group (?P<value>...)")

    matches = iter_matches(args.logs, pattern, args.default_unit)
    selected = matches[args.skip_first :]
    if args.take is not None:
        selected = selected[: args.take]
    values = [float(item["seconds"]) for item in selected]
    if not values:
        raise SystemExit("no step durations remained after filtering")

    result: dict[str, object] = {
        "logs": [str(path) for path in args.logs],
        "matched": len(matches),
        "skipped": args.skip_first,
        "summary": summarize(values, args.global_batch),
    }
    if args.show_samples:
        result["samples"] = selected

    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        summary = result["summary"]
        assert isinstance(summary, dict)
        print(
            f"n={summary['count']} mean={summary['mean_seconds']:.6f}s "
            f"median={summary['median_seconds']:.6f}s p90={summary['p90_seconds']:.6f}s "
            f"stdev={summary['stdev_seconds']:.6f}s "
            f"range=[{summary['min_seconds']:.6f}, {summary['max_seconds']:.6f}]s"
        )
        if "samples_per_second" in summary:
            print(f"throughput={summary['samples_per_second']:.6f} samples/s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
