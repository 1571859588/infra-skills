# PR: Add two hardware-agnostic training skills

This document follows the repository's `PULL_REQUEST_TEMPLATE.md` format and can be
used verbatim as the pull-request body.

## Summary

The repository's purpose is a portable, evidence-driven library of AI-infrastructure
agent skills, but it shipped with a single hardware-specific skill (`optimize-musa-training`,
MUSA-only). This PR adds two skills that are deliberately hardware-agnostic, extracted
from method already validated inside `optimize-musa-training`'s references:

- **`validate-training-correctness`** (new category `training`): proves a training run is
  numerically trustworthy before trusting a new accelerator, framework, or code change.
  Documents the six-layer validation method (operator → module → step → short training →
  production shapes → distributed), a fair A/B protocol, an evidence-table template, and a
  vendor-handoff / negative-result log. Ships `scripts/compare_numerics.py`, a stdlib-only
  tool that summarizes per-tensor differences (max-abs, rel, cosine, non-finite count) with
  a dtype-aware PASS/FAIL gate usable in CI.
- **`measure-and-profile-training`** (new category `observability`): quantifies accelerator
  utilization (MFU/HFU definitions, stable timing protocol) and locates the real bottleneck
  via a Roofline read (compute- vs bandwidth- vs comm-bound). Vendor profilers are treated as
  replaceable examples, not hard dependencies.

Neither skill assumes one OS, IDE, transport, scheduler, or cloud, and both reuse existing
tooling (`compute_mfu.py`) rather than duplicating it. This grows the catalog from 1 to 3
skills across three categories and demonstrates the "extract portable method from a
hardware-specific skill" pattern the project guidance encourages.

## Validation

- [x] `npm test` — in this environment the equivalent `python3 -m pytest tests/` and
      `python3 scripts/validate_repo.py` were run directly (Node/npm unavailable); all 10
      unit tests pass and the validator reports 3 skills with no catalog drift.
- [x] Representative helper-script success cases — `tests/test_compare_numerics.py` exercises
      identical, within-tolerance, and near-identical (cosine) inputs; the CLI PASS path
      returns exit 0.
- [x] Representative failure or boundary cases — same test file exercises exceeding-tolerance
      and non-finite (NaN) inputs; the CLI FAIL path returns non-zero exit, acting as a gate.
- [x] Numerical or behavioral equivalence checks for performance changes — N/A (no performance
      changes; the new script is a comparison/diagnostic tool).

## Evidence And Portability

- [x] Performance claims state workload, versions, warmup, sample size, and metric definition —
      N/A (no performance claims added; `measure-and-profile-training` only *defines* how to
      make such claims).
- [x] The workflow does not assume one client OS, IDE, transport, scheduler, or cloud without
      saying so — both skills are hardware-agnostic; vendor SDK/profiler names appear only as
      swappable examples. `compare_numerics.py` uses only the Python standard library.
- [x] Private hosts, credentials, proprietary paths, and sensitive artifacts are absent — tests
      use `tempfile` fixtures and synthetic numbers; no real credentials or private data.

## Related Issues

- None yet. (New-skill contribution derived from the "new skill opportunities" section of
  `PROGRESS.md`, which itself came from reviewing `optimize-musa-training`'s references.)
