#!/usr/bin/env python3
"""Compute per-bucket and aggregate GPU utilization from explicit FLOP inputs."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


def positive(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("value must be finite and greater than zero")
    return number


def utilization(
    flops_tflop: float,
    step_seconds: float,
    peak_tflops: float,
    devices: int,
    scope: str,
) -> dict[str, float]:
    per_device_flops = flops_tflop if scope == "per-device" else flops_tflop / devices
    achieved = per_device_flops / step_seconds
    return {
        "flops_tflop_per_device_step": per_device_flops,
        "step_seconds": step_seconds,
        "achieved_tflops_per_device": achieved,
        "utilization_fraction": achieved / peak_tflops,
        "utilization_percent": achieved / peak_tflops * 100.0,
    }


def load_config(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("buckets"), list):
        raise ValueError("config must be an object containing a buckets list")
    return data


def bucket_step_weight(bucket: dict[str, Any]) -> float:
    if "weight" in bucket:
        return positive(str(bucket["weight"]))
    if "samples" in bucket and "global_batch_size" in bucket:
        return positive(str(bucket["samples"])) / positive(str(bucket["global_batch_size"]))
    raise ValueError(
        f"bucket {bucket.get('name', '<unnamed>')} needs weight or samples plus global_batch_size"
    )


def compute_config(data: dict[str, Any]) -> dict[str, Any]:
    peak = positive(str(data["peak_tflops_per_device"]))
    devices = int(data.get("devices", 1))
    if devices < 1:
        raise ValueError("devices must be at least one")
    default_scope = data.get("flops_scope", "per-device")
    if default_scope not in {"per-device", "global"}:
        raise ValueError("flops_scope must be per-device or global")

    rows: list[dict[str, Any]] = []
    total_device_flops = 0.0
    total_time = 0.0
    for raw in data["buckets"]:
        scope = raw.get("flops_scope", default_scope)
        if scope not in {"per-device", "global"}:
            raise ValueError("bucket flops_scope must be per-device or global")
        flops = positive(str(raw["flops_tflop_step"]))
        seconds = positive(str(raw["step_seconds"]))
        weight = bucket_step_weight(raw)
        row = utilization(flops, seconds, peak, devices, scope)
        row.update({"name": str(raw.get("name", len(rows))), "step_weight": weight})
        rows.append(row)
        total_device_flops += row["flops_tflop_per_device_step"] * weight
        total_time += seconds * weight

    achieved = total_device_flops / total_time
    return {
        "metric": str(data.get("flops_kind", "unspecified")),
        "peak_tflops_per_device": peak,
        "devices": devices,
        "buckets": rows,
        "aggregate": {
            "achieved_tflops_per_device": achieved,
            "utilization_fraction": achieved / peak,
            "utilization_percent": achieved / peak * 100.0,
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="JSON config for mixed buckets")
    parser.add_argument("--flops-per-device-step-tflop", type=positive)
    parser.add_argument("--flops-global-step-tflop", type=positive)
    parser.add_argument("--step-seconds", type=positive)
    parser.add_argument("--peak-tflops-per-device", type=positive)
    parser.add_argument("--devices", type=int, default=1)
    parser.add_argument(
        "--flops-kind",
        default="unspecified",
        choices=["model-useful", "executed", "profiler-attributed", "unspecified"],
    )
    parser.add_argument("--json", action="store_true", help="emit JSON")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.config:
        result = compute_config(load_config(args.config))
    else:
        direct = [
            args.step_seconds,
            args.peak_tflops_per_device,
        ]
        if any(value is None for value in direct):
            raise SystemExit("direct mode requires --step-seconds and --peak-tflops-per-device")
        if (args.flops_per_device_step_tflop is None) == (args.flops_global_step_tflop is None):
            raise SystemExit("provide exactly one per-device or global FLOP argument")
        if args.devices < 1:
            raise SystemExit("--devices must be at least one")
        if args.flops_per_device_step_tflop is not None:
            flops = args.flops_per_device_step_tflop
            scope = "per-device"
        else:
            flops = args.flops_global_step_tflop
            scope = "global"
        result = {
            "metric": args.flops_kind,
            "peak_tflops_per_device": args.peak_tflops_per_device,
            "devices": args.devices,
            **utilization(flops, args.step_seconds, args.peak_tflops_per_device, args.devices, scope),
        }

    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    elif "aggregate" in result:
        for row in result["buckets"]:
            print(
                f"{row['name']}: {row['achieved_tflops_per_device']:.2f} TFLOPS/device, "
                f"{row['utilization_percent']:.2f}%"
            )
        aggregate = result["aggregate"]
        print(
            f"aggregate: {aggregate['achieved_tflops_per_device']:.2f} TFLOPS/device, "
            f"{aggregate['utilization_percent']:.2f}% ({result['metric']})"
        )
    else:
        print(
            f"{result['achieved_tflops_per_device']:.2f} TFLOPS/device, "
            f"{result['utilization_percent']:.2f}% ({result['metric']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
