"""Tests for scripts/repo_utils.py (frontmatter parsing and skill discovery)."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_UTILS = ROOT / "scripts" / "repo_utils.py"


spec = importlib.util.spec_from_file_location("repo_utils_under_test", REPO_UTILS)
repo_utils = importlib.util.module_from_spec(spec)
sys.modules["repo_utils_under_test"] = repo_utils
spec.loader.exec_module(repo_utils)


GOOD_FRONTMATTER = """---
name: example-skill
description: Example skill description.
license: Apache-2.0
---
# Body
Body content here.
"""


class TestParseFrontmatter(unittest.TestCase):
    def _write(self, text: str) -> Path:
        fh = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False)
        fh.write(text)
        fh.close()
        return Path(fh.name)

    def test_basic(self) -> None:
        path = self._write(GOOD_FRONTMATTER)
        try:
            meta = repo_utils.parse_frontmatter(path)
            self.assertEqual(meta["name"], "example-skill")
            self.assertEqual(meta["description"], "Example skill description.")
            self.assertEqual(meta["license"], "Apache-2.0")
        finally:
            path.unlink(missing_ok=True)

    def test_requires_opening_delimiter(self) -> None:
        path = self._write("# No frontmatter\nbody\n")
        try:
            with self.assertRaises(ValueError):
                repo_utils.parse_frontmatter(path)
        finally:
            path.unlink(missing_ok=True)

    def test_requires_closing_delimiter(self) -> None:
        path = self._write("---\nname: x\n")
        try:
            with self.assertRaises(ValueError):
                repo_utils.parse_frontmatter(path)
        finally:
            path.unlink(missing_ok=True)

    def test_strips_quotes_from_scalar_values(self) -> None:
        text = '---\nname: "quoted"\ndescription: \'also quoted\'\n---\n'
        path = self._write(text)
        try:
            meta = repo_utils.parse_frontmatter(path)
            self.assertEqual(meta["name"], "quoted")
            self.assertEqual(meta["description"], "also quoted")
        finally:
            path.unlink(missing_ok=True)


class TestDiscoverSkills(unittest.TestCase):
    def test_finds_three_level_category_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "accelerators" / "my-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(GOOD_FRONTMATTER, encoding="utf-8")
            skills = repo_utils.discover_skills(root)
            self.assertEqual(len(skills), 1)
            skill = skills[0]
            self.assertEqual(skill.name, "example-skill")  # from frontmatter
            self.assertEqual(skill.category, "accelerators")
            self.assertEqual(skill.directory, skill_dir)

    def test_ignores_two_level_layout_without_category(self) -> None:
        # Repo convention requires skills/<category>/<skill>/.
        # A skill directly under skills/ must be ignored, not crash.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad = root / "skills" / "my-skill"
            bad.mkdir(parents=True)
            (bad / "SKILL.md").write_text(GOOD_FRONTMATTER, encoding="utf-8")
            self.assertEqual(repo_utils.discover_skills(root), [])

    def test_ignores_directories_without_skill_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty = root / "skills" / "cat" / "not-a-skill"
            empty.mkdir(parents=True)
            (empty / "README.md").write_text("hi", encoding="utf-8")
            self.assertEqual(repo_utils.discover_skills(root), [])


if __name__ == "__main__":
    unittest.main()
