from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from repo_utils import discover_skills


REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = REPO_ROOT / "catalog.json"


def render_catalog() -> str:
    skills = discover_skills(REPO_ROOT)
    payload = {
        "schema_version": 1,
        "repository": "open-infra-skills/infra-skills",
        "skills": [
            {
                "name": skill.name,
                "category": skill.category,
                "description": skill.description,
                "path": skill.directory.relative_to(REPO_ROOT).as_posix(),
            }
            for skill in skills
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the repository skill catalog.")
    parser.add_argument("--check", action="store_true", help="Fail if catalog.json is stale.")
    args = parser.parse_args()
    rendered = render_catalog()

    if args.check:
        if not CATALOG_PATH.exists() or CATALOG_PATH.read_text(encoding="utf-8") != rendered:
            print("catalog.json is stale; run `npm run catalog`.", file=sys.stderr)
            return 1
        print("catalog.json is current.")
        return 0

    CATALOG_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Wrote {CATALOG_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
