"""End-to-end tests for the compute_mfu.py helper script (no MUSA hardware needed)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "accelerators" / "optimize-musa-training" / "scripts" / "compute_mfu.py"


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


class TestComputeMfu(unittest.TestCase):
    def test_per_device_mode_basic(self) -> None:
        proc = _run(
            [
                "--flops-per-device-step-tflop", "100",
                "--step-seconds", "1.0",
                "--peak-tflops-per-device", "200",
                "--json",
            ]
        )
        data = json.loads(proc.stdout)
        # 100 TFLOP/device over 1s = 100 TFLOPS/device; /200 peak = 50%
        self.assertEqual(data["achieved_tflops_per_device"], 100.0)
        self.assertAlmostEqual(data["utilization_percent"], 50.0, places=6)

    def test_global_mode_divides_by_devices(self) -> None:
        proc = _run(
            [
                "--flops-global-step-tflop", "200",
                "--step-seconds", "1.0",
                "--peak-tflops-per-device", "100",
                "--devices", "2",
                "--json",
            ]
        )
        data = json.loads(proc.stdout)
        # global 200 TFLOP / 2 devices = 100 TFLOP/device; /100 peak = 100%
        self.assertEqual(data["achieved_tflops_per_device"], 100.0)
        self.assertAlmostEqual(data["utilization_percent"], 100.0, places=6)

    def test_devices_must_be_positive(self) -> None:
        _run(
            [
                "--flops-per-device-step-tflop", "100",
                "--step-seconds", "1.0",
                "--peak-tflops-per-device", "200",
                "--devices", "0",
                "--json",
            ],
            expect_ok=False,
        )

    def test_requires_exactly_one_flop_argument(self) -> None:
        # Neither provided
        _run(
            ["--step-seconds", "1.0", "--peak-tflops-per-device", "200", "--json"],
            expect_ok=False,
        )
        # Both provided
        _run(
            [
                "--flops-per-device-step-tflop", "100",
                "--flops-global-step-tflop", "200",
                "--step-seconds", "1.0",
                "--peak-tflops-per-device", "200",
                "--json",
            ],
            expect_ok=False,
        )

    def test_config_mode_mixed_buckets(self) -> None:
        config = {
            "peak_tflops_per_device": 200,
            "devices": 1,
            "flops_scope": "per-device",
            "flops_kind": "model-useful",
            "buckets": [
                {"name": "b1", "flops_tflop_step": 100, "step_seconds": 1.0, "samples": 10, "global_batch_size": 10},
                {"name": "b2", "flops_tflop_step": 50, "step_seconds": 1.0, "samples": 10, "global_batch_size": 10},
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(config, fh)
            path = fh.name
        try:
            proc = _run(["--config", path, "--json"])
            data = json.loads(proc.stdout)
            # equal weights -> mean of 100 and 50 = 75 TFLOPS/device; /200 = 37.5%
            self.assertAlmostEqual(data["aggregate"]["achieved_tflops_per_device"], 75.0, places=6)
            self.assertAlmostEqual(data["aggregate"]["utilization_percent"], 37.5, places=6)
        finally:
            Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
