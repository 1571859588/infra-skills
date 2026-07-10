from __future__ import annotations

from pathlib import Path
import re
import sys

from repo_utils import NAME_RE, discover_skills


REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ROOT_FILES = {
    "README.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    "LICENSE",
    "catalog.json",
}
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SENSITIVE_PATTERNS = {
    "GitHub personal access token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "private IPv4 address": re.compile(
        r"(?<![0-9.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?![0-9.])"
    ),
    "private datapool path": re.compile(r"(?<![A-Za-z0-9_])/datapool(?:/|\b)"),
    "Windows user profile path": re.compile(r"(?i)\b[A-Z]:\\Users\\[^\\\s]+"),
}


def check_markdown_links(path: Path, errors: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    for raw_target in LINK_RE.findall(text):
        target = raw_target.strip().strip("<>").split(maxsplit=1)[0]
        if not target or target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        file_target = target.split("#", 1)[0]
        if file_target and not (path.parent / file_target).resolve().exists():
            errors.append(f"{path.relative_to(REPO_ROOT)}: broken relative link {target!r}")


def check_sensitive_content(path: Path, errors: list[str]) -> None:
    if path.name == "LICENSE":
        return
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return
    for label, pattern in SENSITIVE_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{path.relative_to(REPO_ROOT)}: possible {label}")


def main() -> int:
    errors: list[str] = []

    for name in sorted(REQUIRED_ROOT_FILES):
        if not (REPO_ROOT / name).is_file():
            errors.append(f"missing required root file: {name}")

    skills = discover_skills(REPO_ROOT)
    if not skills:
        errors.append("no skills found under skills/<category>/<name>/SKILL.md")

    all_skill_files = list((REPO_ROOT / "skills").rglob("SKILL.md"))
    if len(all_skill_files) != len(skills):
        errors.append("every SKILL.md must be exactly at skills/<category>/<name>/SKILL.md")

    seen_names: set[str] = set()
    for skill in skills:
        relative = skill.skill_file.relative_to(REPO_ROOT)
        if not NAME_RE.fullmatch(skill.category):
            errors.append(f"{relative}: category must use lowercase kebab-case")
        if not skill.name:
            errors.append(f"{relative}: missing frontmatter name")
        elif not NAME_RE.fullmatch(skill.name):
            errors.append(f"{relative}: name must use lowercase kebab-case")
        elif skill.name != skill.directory.name:
            errors.append(f"{relative}: name must match directory {skill.directory.name!r}")
        elif skill.name in seen_names:
            errors.append(f"{relative}: duplicate skill name {skill.name!r}")
        seen_names.add(skill.name)

        if len(skill.description) < 40:
            errors.append(f"{relative}: description is too short to define a useful trigger boundary")
        if len(skill.skill_file.read_text(encoding="utf-8").splitlines()) > 500:
            errors.append(f"{relative}: SKILL.md exceeds 500 lines")
        if (skill.directory / "README.md").exists():
            errors.append(f"{relative}: do not add README.md inside a skill directory")

        for markdown in skill.directory.rglob("*.md"):
            check_markdown_links(markdown, errors)
        for script in skill.directory.rglob("*.py"):
            try:
                compile(script.read_text(encoding="utf-8"), str(script), "exec")
            except SyntaxError as exc:
                errors.append(f"{script.relative_to(REPO_ROOT)}: Python syntax error: {exc}")

    text_extensions = {".md", ".py", ".json", ".yaml", ".yml", ".toml", ".txt"}
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or path.suffix.lower() not in text_extensions:
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        check_sensitive_content(path, errors)
        if path.suffix.lower() in {".md", ".py", ".yaml", ".yml"}:
            text = path.read_text(encoding="utf-8")
            if re.search(r"\b(?:TODO|FIXME)\b", text):
                errors.append(f"{path.relative_to(REPO_ROOT)}: unresolved TODO or FIXME")

    if errors:
        print("Repository validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(f"Validated {len(skills)} skill(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
