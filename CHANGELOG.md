# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows semantic versioning for repository releases.

## [Unreleased]

### Added

- Initial categorized AI infrastructure skill library.
- `optimize-musa-training` skill for evidence-driven MUSA training profiling and optimization.
- Deterministic catalog generation, repository validation, and GitHub Actions checks.
- `tests/` suite: zero-dependency `unittest` coverage for `scripts/repo_utils.py`
  (frontmatter parsing and skill discovery) and for the `compute_mfu.py` and
  `summarize_steps.py` helper scripts. Runs without MUSA hardware.
- `test:py` npm script, included in `npm test`, and an explicit Python test step in
  `.github/workflows/validate.yml`.

### Fixed

- `summarize_steps.py` now rejects a non-positive `--global-batch` instead of emitting a
  misleading `samples_per_second`.

### Changed

- `npm test` now runs repository validation, catalog freshness check, and the Python
  helper tests in sequence.
