"""End-to-end tests for the summarize_steps.py helper script (no MUSA hardware needed)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "accelerators" / "optimize-musa-training" / "scripts" / "summarize_steps.py"


def _write_log(lines: list[str]) -> str:
    fh = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
    fh.write("\n".join(lines) + "\n")
    fh.close()
    return fh.name


def _run(args, expect_ok=True):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )
    if expect_ok:
        assert proc.returncode == 0, proc.stderr
    else:
        assert proc.returncode != 0, proc.stdout
    return proc


class TestSummarizeSteps(unittest.TestCase):
    def test_basic_mean_and_samples_per_second(self) -> None:
        log = _write_log([
            "iter time: 1.0s",
            "step time: 3.0s",
            "delta time: 2.0s",
        ])
        try:
            proc = _run([log, "--global-batch", "8", "--json"])
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["mean_seconds"], 2.0)
            # samples_per_second = global_batch / mean_seconds = 8 / 2 = 4
            self.assertEqual(data["summary"]["samples_per_second"], 4.0)
        finally:
            Path(log).unlink(missing_ok=True)

    def test_supports_millisecond_unit(self) -> None:
        log = _write_log([
            "step time: 1000ms",
            "step time: 2000ms",
        ])
        try:
            proc = _run([log, "--json"])
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["mean_seconds"], 1.5)
        finally:
            Path(log).unlink(missing_ok=True)

    def test_skip_first_and_take(self) -> None:
        log = _write_log([
            "iter time: 9.0s",   # skipped
            "iter time: 1.0s",
            "iter time: 3.0s",
            "iter time: 7.0s",   # beyond take=2
        ])
        try:
            proc = _run([log, "--skip-first", "1", "--take", "2", "--json"])
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["mean_seconds"], 2.0)
            self.assertEqual(data["summary"]["count"], 2)
        finally:
            Path(log).unlink(missing_ok=True)

    def test_global_batch_must_be_positive(self) -> None:
        log = _write_log(["iter time: 1.0s"])
        try:
            _run([log, "--global-batch", "0", "--json"], expect_ok=False)
            _run([log, "--global-batch", "-4", "--json"], expect_ok=False)
        finally:
            Path(log).unlink(missing_ok=True)

    def test_take_must_be_positive(self) -> None:
        log = _write_log(["iter time: 1.0s"])
        try:
            _run([log, "--take", "0"], expect_ok=False)
        finally:
            Path(log).unlink(missing_ok=True)

    def test_no_values_after_filtering_errors(self) -> None:
        log = _write_log(["iter time: 1.0s"])
        try:
            _run([log, "--skip-first", "5", "--json"], expect_ok=False)
        finally:
            Path(log).unlink(missing_ok=True)

    def test_missing_log_file_errors(self) -> None:
        _run(["/nonexistent/path/to.log"], expect_ok=False)


if __name__ == "__main__":
    unittest.main()
