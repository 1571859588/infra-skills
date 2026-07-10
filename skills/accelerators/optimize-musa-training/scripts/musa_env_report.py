#!/usr/bin/env python3
"""Collect a sanitized MUSA software and device environment report."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


COMMANDS = {
    "mthreads_gmi_version": ["mthreads-gmi", "--version"],
    "mthreads_gmi_devices": ["mthreads-gmi", "-L"],
    "mcc_version": ["mcc", "--version"],
    "mcu_version": ["mcu", "--version"],
    "msys_version": ["msys", "--version"],
}

PACKAGES = (
    "torch",
    "torch-musa",
    "torch_musa",
    "flash-attn",
    "flash_attn",
    "triton",
    "accelerate",
)

SAFE_ENV_KEYS = (
    "CUDA_VISIBLE_DEVICES",
    "MUSA_VISIBLE_DEVICES",
    "MTHREADS_VISIBLE_DEVICES",
    "DS_ACCELERATOR",
    "TORCH_COMPILE_DISABLE",
    "PYTORCH_MUSA_ALLOC_CONF",
)


def sanitize_text(value: str) -> str:
    value = re.sub(r"(?i)(UUID\s*:\s*)\S+", r"\1<redacted>", value)
    value = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<redacted-ip>", value)
    value = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "<redacted-email>", value)
    value = re.sub(r"/home/[^/\s]+", "/home/<redacted>", value)
    return value


def run_command(argv: list[str], timeout: float) -> dict[str, Any]:
    executable = shutil.which(argv[0])
    if executable is None:
        return {"available": False, "argv": argv}
    try:
        completed = subprocess.run(
            [executable, *argv[1:]],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"available": True, "argv": argv, "timeout": True}
    except OSError as exc:
        return {
            "available": True,
            "argv": argv,
            "error": f"{type(exc).__name__}: {exc}",
        }
    return {
        "available": True,
        "argv": argv,
        "returncode": completed.returncode,
        "stdout": sanitize_text(completed.stdout.strip()),
        "stderr": sanitize_text(completed.stderr.strip()),
    }


def package_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return versions


def torch_report() -> dict[str, Any]:
    try:
        import torch
    except Exception as exc:  # pragma: no cover - depends on target environment
        return {"import_ok": False, "error": f"{type(exc).__name__}: {exc}"}

    result: dict[str, Any] = {
        "import_ok": True,
        "version": getattr(torch, "__version__", None),
        "has_musa_namespace": hasattr(torch, "musa"),
    }
    if not hasattr(torch, "musa"):
        return result
    try:
        result["musa_available"] = bool(torch.musa.is_available())
        result["musa_device_count"] = int(torch.musa.device_count())
        devices: list[dict[str, Any]] = []
        for index in range(result["musa_device_count"]):
            properties = torch.musa.get_device_properties(index)
            devices.append(
                {
                    "index": index,
                    "name": getattr(properties, "name", None),
                    "total_memory_bytes": getattr(properties, "total_memory", None),
                    "multi_processor_count": getattr(properties, "multi_processor_count", None),
                }
            )
        result["devices"] = devices
    except Exception as exc:  # pragma: no cover - depends on target environment
        result["musa_probe_error"] = f"{type(exc).__name__}: {exc}"
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write JSON to this path")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--include-hostname", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.timeout <= 0:
        raise SystemExit("--timeout must be greater than zero")

    report: dict[str, Any] = {
        "schema_version": 1,
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": sys.version.split()[0],
            "container_hint": Path("/.dockerenv").exists(),
        },
        "safe_environment": {key: os.environ[key] for key in SAFE_ENV_KEYS if key in os.environ},
        "packages": package_versions(),
        "torch": torch_report(),
        "commands": {name: run_command(argv, args.timeout) for name, argv in COMMANDS.items()},
    }
    if args.include_hostname:
        report["platform"]["hostname"] = platform.node()

    payload = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
