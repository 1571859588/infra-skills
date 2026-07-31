"""Tests for skills/training/validate-training-correctness/scripts/compare_numerics.py."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "training" / "validate-training-correctness" / "scripts" / "compare_numerics.py"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location("compare_numerics_under_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


cn = _load(SCRIPT)


class TestFlatten(unittest.TestCase):
    def test_scalar_dict(self) -> None:
        self.assertEqual(cn._flatten({"values": 2.5}), [2.5])

    def test_nested_list(self) -> None:
        self.assertEqual(cn._flatten({"values": [[1.0, 2.0], [3.0]]}), [1.0, 2.0, 3.0])

    def test_plain_list(self) -> None:
        self.assertEqual(cn._flatten([1.0, 2.0]), [1.0, 2.0])


class TestCompare(unittest.TestCase):
    def test_identical_passes(self) -> None:
        base = [1.0, 2.0, 3.0]
        res = cn.compare(base, list(base), "t", max_abs=1e-2, max_rel=5e-2)
        self.assertEqual(res["verdict"], "PASS")
        self.assertEqual(res["non_finite"], 0)

    def test_within_tolerance_passes(self) -> None:
        base = [1.0, 2.0, 3.0]
        cand = [1.001, 2.002, 3.003]
        res = cn.compare(base, cand, "t", max_abs=1e-2, max_rel=5e-2)
        self.assertEqual(res["verdict"], "PASS")

    def test_exceeds_abs_fails(self) -> None:
        base = [1.0, 2.0, 3.0]
        cand = [1.05, 2.0, 3.0]
        res = cn.compare(base, cand, "t", max_abs=1e-2, max_rel=5e-2)
        self.assertEqual(res["verdict"], "FAIL")

    def test_non_finite_fails(self) -> None:
        base = [1.0, 2.0, 3.0]
        cand = [1.0, float("nan"), 3.0]
        res = cn.compare(base, cand, "t", max_abs=1e-2, max_rel=5e-2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertEqual(res["non_finite"], 1)

    def test_cosine_near_one_for_similar(self) -> None:
        base = [1.0, 2.0, 3.0]
        cand = [1.01, 2.01, 3.01]
        res = cn.compare(base, cand, "t", max_abs=1e-2, max_rel=5e-2)
        self.assertGreater(res["cosine"], 0.999)


class TestMainCli(unittest.TestCase):
    def _write(self, root: Path, name: str, values) -> Path:
        p = root / name
        p.write_text(json.dumps({"name": name, "values": values}), encoding="utf-8")
        return p

    def test_cli_pass_exit_zero(self) -> None:
        root = Path(tempfile.mkdtemp())
        a = self._write(root, "a.json", [1.0, 2.0, 3.0])
        b = self._write(root, "b.json", [1.001, 2.001, 3.001])
        rc = cn.main(["--baseline", str(a), "--candidate", str(b),
                      "--name", "step", "--dtype", "bf16"])
        self.assertEqual(rc, 0)

    def test_cli_fail_exit_nonzero(self) -> None:
        root = Path(tempfile.mkdtemp())
        a = self._write(root, "a.json", [1.0, 2.0, 3.0])
        b = self._write(root, "b.json", [1.2, 2.0, 3.0])
        rc = cn.main(["--baseline", str(a), "--candidate", str(b),
                      "--name", "step", "--dtype", "bf16"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
