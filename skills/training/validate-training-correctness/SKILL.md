---
name: validate-training-correctness
description: >-
  Validate the numerical correctness of a model training run before trusting a new
  accelerator, framework, or code change. Use when you need a numerical-equivalence
  check, regression test, fair A/B comparison, vendor handoff report, or to reproduce
  and explain a divergence. Trigger terms: "is the run correct", "numerical
  equivalence", "A/B test training", "training regression", "vendor handoff",
  "reproduce divergence", "correctness gate".
license: Apache-2.0
---

# Validate Training Correctness

Use this skill when a training run must be proven numerically trustworthy before you
rely on it — because the accelerator, framework, or code changed, or because you are
handing results to a vendor or another team. It is hardware-agnostic: it describes the
*method*, not any one SDK.

## When to use

- A new accelerator, driver, or vendor SDK version is in play.
- You changed the training code, parallel strategy, or precision and must prove no
  silent regression.
- You need a defensible A/B comparison between two configurations.
- You must produce a vendor handoff artifact that another team can reproduce.

## When NOT to use

- You are only tuning throughput and have already gated correctness once for this code
  path. Hand off to a profiling skill instead.
- The model is athrowaway smoke test; a single forward/backward sanity check suffices.

## Workflow

1. **Freeze a baseline.** Record the exact software stack, commit, config, and seed of
   a run you already trust. Keep this immutable; every later comparison references it.
2. **Validate in layers** (cheapest first, see `references/correctness-method.md`):
   operator → module → single step → short training → production shapes → distributed.
   Stop and localize at the first layer that diverges.
3. **Run a fair A/B.** Match batch size, seed, and data order; vary only the one
   variable under test. Use `scripts/compare_numerics.py` to summarize per-tensor
   differences against the baseline.
4. **Pass the acceptance checklist** before declaring correctness:
   - All layers match within the dtype-appropriate tolerance.
   - No non-finite (NaN/Inf) appeared in any compared tensor.
   - The divergence, if any, is explained and bounded, not merely "small".
5. **Log useful negative results.** When a configuration fails, record what you tried
   and what did not work so the next person does not repeat it (see
   `references/vendor-handoff.md`).
6. **Write the vendor handoff.** Capture the frozen baseline, the A/B protocol, and the
   evidence table so another team can reproduce the conclusion.

## Progressive disclosure

- `references/correctness-method.md` — the six-layer method, tolerances, and the
  evidence table template.
- `references/vendor-handoff.md` — baseline freeze template, A/B protocol, and negative
  result log.

## Guardrails

- Never weaken numerics (lower precision, disabled checks) to make a comparison "pass".
- A comparison is only valid if the *only* difference is the variable under test.
- If you cannot explain a divergence, do not ship; localize further before declaring
  correctness.
