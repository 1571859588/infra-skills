# Contributing

Contributions that turn hard-won AI infrastructure knowledge into reproducible agent workflows are welcome.

## Before You Start

- Search the catalog and open issues for overlapping work.
- Prefer improving an existing skill when the workflow belongs to the same problem boundary.
- Open a skill request for a broad or cross-cutting proposal so maintainers can agree on category and scope.
- Do not contribute private runbooks, credentials, internal hostnames, proprietary reports, or customer data.

## Add A Skill

Create the skill at:

```text
skills/<category>/<skill-name>/SKILL.md
```

Use lowercase kebab-case for both category and skill directories. The frontmatter `name` must match the skill directory exactly.

Keep the skill self-contained:

- `SKILL.md` contains routing, guardrails, and the main workflow;
- `references/` contains deeper material loaded only when needed;
- `scripts/` contains deterministic helpers that are safer or more repeatable than generated shell snippets;
- `agents/` contains optional agent metadata.

Do not add a second README inside the skill directory. The root catalog and `SKILL.md` are the public entry points.

## Authoring Standard

- Write instructions in the imperative voice.
- Define the trigger boundary in the frontmatter description.
- State the invariants that must not change during optimization.
- Separate application timing, runtime traces, and kernel metrics.
- Include commands as adaptable templates rather than private environment copies.
- Cite primary vendor documentation for unstable technical facts.
- Include correctness checks, expected artifacts, and stop conditions.
- Keep `SKILL.md` below 500 lines by moving deep reference material into `references/`.

## Validate

Generate the catalog after adding or renaming a skill:

```bash
npm run catalog
```

Run all repository checks:

```bash
npm test
```

If the skill includes scripts, run representative success and failure cases. Tests must not require access to private infrastructure.

## Pull Requests

Keep each pull request focused. In the description, include:

- the user problem and trigger phrases;
- the workflow or evidence added;
- validation commands and results;
- portability and security considerations;
- any hardware, software, or access limitations.

Performance claims must include workload shape, versions, warmup policy, sample size, and the exact metric definition. Small improvements should be repeated with reversed A/B order.

By contributing, you agree that your contribution is licensed under Apache-2.0 and that you have the right to submit it.
