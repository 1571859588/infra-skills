"""Tests for scripts/validate_repo.py catalog consistency checks."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
VALIDATE = SCRIPTS / "validate_repo.py"
REPO_UTILS = SCRIPTS / "repo_utils.py"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


repo_utils = _load("repo_utils_for_validate", REPO_UTILS)
validate = _load("validate_repo_for_test", VALIDATE)


SKILL_MD = """---
name: example-skill
description: Example skill used by the validate_repo test suite.
license: Apache-2.0
---
# Example Skill

Body content.
"""

SKILL_PATH = "skills/accelerators/example-skill"


class TestCheckCatalog(unittest.TestCase):
    def _make_repo(self, skill_dirs, catalog_entries):
        root = Path(tempfile.mkdtemp())
        for rel in skill_dirs:
            skill_file = root / "skills" / rel / "SKILL.md"
            skill_file.parent.mkdir(parents=True, exist_ok=True)
            skill_file.write_text(SKILL_MD, encoding="utf-8")
        if catalog_entries is not None:
            (root / "catalog.json").write_text(
                json.dumps({"skills": catalog_entries}), encoding="utf-8"
            )
        return root

    def _skills(self, root):
        return repo_utils.discover_skills(root)

    def test_consistent_catalog_passes(self) -> None:
        root = self._make_repo(
            ["accelerators/example-skill"],
            [
                {
                    "name": "example-skill",
                    "category": "accelerators",
                    "description": "Example skill used by the validate_repo test suite.",
                    "path": SKILL_PATH,
                }
            ],
        )
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertEqual(errors, [])

    def test_missing_entry_on_disk(self) -> None:
        root = self._make_repo(
            ["accelerators/example-skill"],
            [
                {
                    "name": "example-skill",
                    "category": "accelerators",
                    "description": "Example skill used by the validate_repo test suite.",
                    "path": SKILL_PATH,
                },
                {
                    "name": "orphan-skill",
                    "category": "accelerators",
                    "description": "No matching SKILL.md on disk.",
                    "path": "skills/accelerators/orphan-skill",
                },
            ],
        )
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertTrue(any("orphan-skill" in e for e in errors))

    def test_undocumented_disk_skill(self) -> None:
        root = self._make_repo(
            ["accelerators/example-skill", "accelerators/undocumented-skill"],
            [
                {
                    "name": "example-skill",
                    "category": "accelerators",
                    "description": "Example skill used by the validate_repo test suite.",
                    "path": SKILL_PATH,
                }
            ],
        )
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertTrue(any("undocumented-skill" in e for e in errors))

    def test_empty_description_rejected(self) -> None:
        root = self._make_repo(
            ["accelerators/example-skill"],
            [
                {
                    "name": "example-skill",
                    "category": "accelerators",
                    "description": "",
                    "path": SKILL_PATH,
                }
            ],
        )
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertTrue(any("missing a description" in e for e in errors))

    def test_invalid_name_rejected(self) -> None:
        root = self._make_repo(
            ["accelerators/example-skill"],
            [
                {
                    "name": "Example_Skill",
                    "category": "accelerators",
                    "description": "Example skill used by the validate_repo test suite.",
                    "path": SKILL_PATH,
                }
            ],
        )
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertTrue(any("lowercase kebab-case" in e for e in errors))

    def test_duplicate_path_rejected(self) -> None:
        root = self._make_repo(
            ["accelerators/example-skill"],
            [
                {
                    "name": "example-skill",
                    "category": "accelerators",
                    "description": "First entry.",
                    "path": SKILL_PATH,
                },
                {
                    "name": "example-skill-dupe",
                    "category": "accelerators",
                    "description": "Second entry with the same path.",
                    "path": SKILL_PATH,
                },
            ],
        )
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertTrue(any("duplicate path" in e for e in errors))

    def test_unparseable_catalog_reports_error(self) -> None:
        root = self._make_repo(["accelerators/example-skill"], None)
        (root / "catalog.json").write_text("{not valid json", encoding="utf-8")
        errors: list[str] = []
        validate.check_catalog(self._skills(root), errors, root)
        self.assertTrue(any("cannot read or parse" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
