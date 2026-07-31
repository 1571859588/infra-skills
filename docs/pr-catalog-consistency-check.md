# PR: Enforce catalog.json consistency in validate_repo.py

This document follows the repository's `PULL_REQUEST_TEMPLATE.md` format and can be
used verbatim as the pull-request body.

## Summary

AGENTS.md states that `catalog.json` is generated output and must stay in sync with
the skills on disk (updated via `npm run catalog`, never hand-edited). However, the
repository validator (`scripts/validate_repo.py`) never checked this: when the
generated catalog drifts from the on-disk skills (manual edit, missed regeneration,
duplicate or missing entries), skill discovery and the catalog view become wrong and
CI cannot catch it.

This PR adds `check_catalog()` to `validate_repo.py`, alongside the existing
frontmatter / link / sensitive-content / line-count checks, to enforce catalog
consistency with the `skills/` tree:

- Detects catalog entries that reference skills not present on disk (stale/extra entries).
- Detects on-disk skills missing from the catalog (missing entries).
- Flags duplicate catalog paths, empty `description`, and invalid (non-lowercase
  kebab-case) `name` / `category`.
- Tolerates the `path` field emitted by `build_catalog.py` and legacy `dir` / `dir_path`
  keys.

The check uses only the standard library and applies to the current tree directly
(EXIT=0).

## Validation

- [x] `npm test` (repository validation + catalog freshness check + Python helper
      tests) — note: in this environment the equivalent `python` commands were run
      directly because `npm`/Node was unavailable; all stages pass (26 unit tests).
- [x] Representative helper-script success cases (`tests/test_validate_repo.py`: a
      catalog matching the disk reports zero errors).
- [x] Representative failure or boundary cases (`tests/test_validate_repo.py`: extra
      entry, missing on-disk skill, duplicate path, empty description, invalid name,
      and unparseable catalog are all caught).
- [x] Numerical or behavioral equivalence checks for performance changes — N/A (no
      performance changes in this PR).

## Evidence And Portability

- [x] Performance claims state workload, versions, warmup, sample size, and metric
      definition — N/A (no performance claims added).
- [x] The workflow does not assume one client OS, IDE, transport, scheduler, or cloud
      without saying so — the validator uses only the standard library; path matching
      follows the `path` semantics of `build_catalog.py`.
- [x] Private hosts, credentials, proprietary paths, and sensitive artifacts are absent
      — tests run against isolated `tempfile` directories; no credentials or private data.

## Related Issues

- None yet. (Repository-health hardening; no tracked Issue. Related to the catalog
  consistency requirement in `AGENTS.md` and noted in `PROGRESS.md`.)
