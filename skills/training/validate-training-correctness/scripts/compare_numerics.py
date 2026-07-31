#!/usr/bin/env python3
"""Compare two numeric tensors (or summaries) for training-correctness checks.

Hardware-agnostic: reads JSON files produced by any framework/accelerator and reports
absolute/relative differences, cosine similarity, and a non-finite count. Supports a
dtype-aware tolerance so a run can be gated PASS/FAIL without trusting "it looks close".

Input format (one JSON object per file):

    {"name": "step_loss", "values": [float, ...]}   # a flat list of numbers
    # or a single scalar:
    {"name": "loss", "values": 2.311}

The "values" may also be nested lists; they are flattened.

Usage:
    python3 compare_numerics.py --baseline a.json --candidate b.json \
        --dtype bf16 --max-abs 1e-2 --max-rel 5e-2

Exit code is non-zero when any compared tensor exceeds tolerance, so it can act as a
correctness gate in CI.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def _flatten(obj):
    out: list[float] = []
    if isinstance(obj, (int, float)):
        out.append(float(obj))
    elif isinstance(obj, dict):
        out.extend(_flatten(obj.get("values")))
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            out.extend(_flatten(item))
    return out


def _load(path: Path) -> list[float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "values" in data:
        values = _flatten(data["values"])
    elif isinstance(data, (list, tuple)):
        values = _flatten(list(data))
    else:
        values = _flatten(data)
    if not values:
        raise ValueError(f"{path}: no numeric values found")
    return values


def _non_finite(values: list[float]) -> int:
    return sum(1 for v in values if not math.isfinite(v))


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return float("nan")
    return dot / (na * nb)


def compare(baseline: list[float], candidate: list[float], name: str,
            max_abs: float, max_rel: float) -> dict:
    n = min(len(baseline), len(candidate))
    if n == 0:
        raise ValueError("empty tensor after alignment")
    b = baseline[:n]
    c = candidate[:n]
    max_abs_diff = max(abs(x - y) for x, y in zip(b, c))
    denom = max(abs(x) for x in b) or 1.0
    rel_diff = max_abs_diff / denom
    non_finite = _non_finite(c)
    cosine = _cosine(b, c)
    verdict = "PASS" if (max_abs_diff <= max_abs and rel_diff <= max_rel
                         and non_finite == 0) else "FAIL"
    return {
        "name": name,
        "n": n,
        "max_abs_diff": max_abs_diff,
        "rel_diff": rel_diff,
        "non_finite": non_finite,
        "cosine": cosine,
        "verdict": verdict,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline", required=True, type=Path,
                        help="JSON file with baseline values")
    parser.add_argument("--candidate", required=True, type=Path,
                        help="JSON file with candidate values")
    parser.add_argument("--name", default="tensor", help="label for the report row")
    parser.add_argument("--dtype", default="bf16",
                        choices=["fp32", "bf16", "fp16"],
                        help="dtype governs default tolerances if not overridden")
    parser.add_argument("--max-abs", type=float, default=None,
                        help="absolute tolerance (overrides dtype default)")
    parser.add_argument("--max-rel", type=float, default=None,
                        help="relative tolerance (overrides dtype default)")
    args = parser.parse_args(argv)

    defaults = {"fp32": (1e-5, 1e-4), "bf16": (1e-2, 5e-2), "fp16": (1e-2, 5e-2)}
    max_abs = args.max_abs if args.max_abs is not None else defaults[args.dtype][0]
    max_rel = args.max_rel if args.max_rel is not None else defaults[args.dtype][1]

    baseline = _load(args.baseline)
    candidate = _load(args.candidate)
    if len(baseline) != len(candidate):
        print(f"WARNING: length mismatch baseline={len(baseline)} "
              f"candidate={len(candidate)}; comparing first {min(len(baseline), len(candidate))}",
              file=sys.stderr)

    result = compare(baseline, candidate, args.name, max_abs, max_rel)
    print(f"| {result['name']} | n={result['n']} | "
          f"max_abs={result['max_abs_diff']:.3e} | rel={result['rel_diff']:.3e} | "
          f"nonfinite={result['non_finite']} | cosine={result['cosine']:.6f} | "
          f"{result['verdict']} |")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
