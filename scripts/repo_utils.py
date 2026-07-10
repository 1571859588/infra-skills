from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    category: str
    directory: Path
    skill_file: Path


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing opening YAML frontmatter delimiter")

    try:
        end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("missing closing YAML frontmatter delimiter") from exc

    values: dict[str, str] = {}
    block_key: str | None = None
    block_parts: list[str] = []

    def finish_block() -> None:
        nonlocal block_key, block_parts
        if block_key is not None:
            values[block_key] = " ".join(part.strip() for part in block_parts if part.strip())
        block_key = None
        block_parts = []

    for line in lines[1:end]:
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?$", line)
        if match:
            finish_block()
            key, raw_value = match.groups()
            value = (raw_value or "").strip()
            if value in {"|", ">", "|-", ">-", "|+", ">+"}:
                block_key = key
            else:
                values[key] = value.strip("\"'")
        elif block_key is not None and (line.startswith(" ") or not line.strip()):
            block_parts.append(line)
        elif line.strip() and not line.lstrip().startswith("#"):
            raise ValueError(f"unsupported frontmatter line: {line!r}")
    finish_block()
    return values


def discover_skills(repo_root: Path) -> list[Skill]:
    skills_root = repo_root / "skills"
    discovered: list[Skill] = []
    for path in sorted(skills_root.glob("*/*/SKILL.md")):
        relative = path.relative_to(repo_root)
        category = relative.parts[1]
        directory = path.parent
        metadata = parse_frontmatter(path)
        discovered.append(
            Skill(
                name=metadata.get("name", ""),
                description=metadata.get("description", ""),
                category=category,
                directory=directory,
                skill_file=path,
            )
        )
    return discovered
