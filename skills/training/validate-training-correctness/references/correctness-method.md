# Correctness Method (hardware-agnostic)

This reference describes *how* to prove a training run is numerically trustworthy. It
is independent of any one accelerator or framework: replace "vendor SDK" with the
toolchain you are qualifying.

## Freeze a baseline first

Before any comparison, record an immutable baseline you already trust:

- Software stack: framework, vendor SDK, driver, and compiler versions.
- Code: exact commit or tag of the training code and config.
- Determinism inputs: global seed, data order/shuffle seed, and any dropout seeds.
- Hardware: accelerator model and count, interconnect if distributed.

Keep this frozen. Every later comparison references it; changing the baseline mid-flight
invalidates prior evidence.

## Validate in layers (cheapest first)

Localize divergence by checking the smallest unit that can fail, then escalate only if
it passes.

| Layer | What to compare | Typical tolerance (bf16/fp16) | Typical tolerance (fp32) |
| --- | --- | --- | --- |
| Operator | One op vs reference (e.g. matmul, layernorm) | abs ≤ 1e-2, rel ≤ 5e-2 | abs ≤ 1e-5, rel ≤ 1e-4 |
| Module | A nn.Module forward/backward vs reference | abs ≤ 1e-2, rel ≤ 5e-2 | abs ≤ 1e-5, rel ≤ 1e-4 |
| Single step | One optimizer step loss + grad norms | abs ≤ 1e-2, rel ≤ 5e-2 | abs ≤ 1e-5, rel ≤ 1e-4 |
| Short training | Loss curve over N steps (N≈50–200) | curve within ~1–2% after warmup | curve within ~1e-3 |
| Production shapes | Real batch/sequence shapes, not toy | same as above | same as above |
| Distributed | Same config, 1 vs N devices | step loss matches within tolerance | step loss matches within tolerance |

Tolerances are starting points, not laws. The binding rule: the *only* difference
between the two runs is the variable under test. If you cannot explain a divergence,
tighten the comparison (smaller layer, fixed seed, single device) until you can.

## A/B comparison protocol

- Match everything except the one variable: same batch size, seed, data order, and
  precision.
- Prefer comparing *trajectories* (loss/grad at each step) over single endpoints; a
  curve that converges to the same place but differs early is a real signal.
- Report both absolute and relative differences, plus a non-finite count, using
  `scripts/compare_numerics.py`.

## Evidence table template

Fill one row per layer. A run is "correct" only when every row passes.

```
| Layer        | Metric            | Baseline   | Candidate  | MaxAbsDiff | RelDiff | NonFinite | Verdict |
|--------------|-------------------|------------|------------|------------|---------|-----------|---------|
| Operator     | matmul out        | 0.8123     | 0.8121     | 2.0e-4     | 2.5e-4  | 0         | PASS    |
| Module       | block fwd         | 1.044      | 1.045      | 1.1e-3     | 1.0e-3  | 0         | PASS    |
| Single step  | step loss         | 2.311      | 2.314      | 3.0e-3     | 1.3e-3  | 0         | PASS    |
| Short train  | loss@step100      | 1.902      | 1.908      | 6.0e-3     | 3.2e-3  | 0         | PASS    |
| Production   | loss@step100      | 1.877      | 1.881      | 4.0e-3     | 2.1e-3  | 0         | PASS    |
| Distributed  | step loss (8 dev) | 2.298      | 2.301      | 3.0e-3     | 1.3e-3  | 0         | PASS    |
```

Negative results are useful: if a layer fails, record the exact config that failed and
what you changed next, so the work is not repeated.
