---
name: measure-and-profile-training
description: >-
  Measure and profile a model training run to quantify accelerator utilization and
  locate the real bottleneck before optimizing. Use when you need MFU/HFU, stable
  step-time measurement, framework-level instrumentation, or a Roofline explanation of
  why a model is compute- or bandwidth-bound. Trigger terms: "what is my MFU", "measure
  GPU/MUSA utilization", "profile training step", "why is training slow", "Roofline",
  "bottleneck analysis", "HFU vs MFU".
license: Apache-2.0
---

# Measure and Profile Training

Use this skill before optimizing a training run. Measurement first: you cannot improve
what you have not quantified, and premature optimization hides behind a wrong bottleneck.
It is hardware-agnostic — it defines the *metrics and protocol*, using vendor tools only
as replaceable examples.

## When to use

- You need a utilization number (MFU/HFU) to argue for or against a change.
- Training is slower than expected and you must find the bottleneck (compute vs
  memory bandwidth vs communication).
- You want a stable, reproducible step-time measurement to track over time.

## When NOT to use

- You have not yet gated correctness; measure correctness first (see
  `validate-training-correctness`).
- You only need a one-off microbenchmark of a single kernel.

## Workflow

1. **Name the metrics.** MFU = achieved FLOPs / theoretical peak FLOPs. HFU = achieved
   FLOPs / *effective* peak (accounts for TensorCore/matrix-unit shape penalties). See
   `references/measurement-method.md`.
2. **Measure step time stably.** Warm up, then time many steps; report median and
   spread, never a single step. Use `scripts/compute_mfu.py` (lives in the
   `optimize-musa-training` skill) or your own harness.
3. **Instrument at the framework layer.** Prefer framework profilers over ad-hoc
   timers so you capture kernel launch, memcpy, and comm, not just your code.
4. **Classify the bottleneck with Roofline.** Plot operational intensity vs performance
   to read compute- vs bandwidth-bound. See `references/roofline-explained.md`.
5. **Record evidence, not vibes.** Keep the measurement protocol (seed, batch, steps,
   device count) so the number is reproducible and comparable later.

## Progressive disclosure

- `references/measurement-method.md` — MFU/HFU definitions, stable timing protocol,
  and what the numbers do and do not mean.
- `references/roofline-explained.md` — how to read a Roofline plot and the usual
  conclusions (compute-bound vs bandwidth-bound vs comm-bound).

## Guardrails

- Never report MFU from a cold or single step; it is meaningless.
- HFU and MFU answer different questions; state which you measured.
- A low number is a finding, not a failure — locate the bottleneck before changing code.
