# Vendor Handoff & Negative-Result Log

When a training run is proven correct (or a divergence is found and explained), produce
an artifact another team can reproduce. This reference holds the templates.

## Baseline freeze template

```
BASELINE (immutable)
- Framework:        <name> <version>
- Vendor SDK:       <name> <version>        # e.g. the accelerated backend
- Driver/compiler:  <version>
- Code:             <repo> @ <commit/tag>
- Config:           <path or inline>
- Seed (global):    <int>
- Seed (data order):<int>
- Precision:        <fp32 | bf16 | fp16 | mixed>
- Hardware:         <accelerator model> x <count>
- Interconnect:     <none | <name>>
```

## A/B protocol template

```
A/B
- Variable under test: <only this differs between baseline and candidate>
- Held constant:       batch size, seed, data order, precision, topology
- Steps compared:      <N>
- Comparison tool:     scripts/compare_numerics.py
- Tolerance basis:     <dtype-appropriate, see correctness-method.md>
```

## Evidence summary

Point to the filled evidence table from `correctness-method.md`. A handoff is complete
only when: every layer verdict is PASS (or a failure is explained and bounded), and a
second engineer could re-run the same commands and reach the same verdict.

## Negative-result log (record what did NOT work)

This prevents repeated effort. Keep it even when the run is correct — it documents
dead ends avoided.

```
NEGATIVE RESULT
- Date:        <YYYY-MM-DD>
- Attempt:     <what was tried, e.g. "enable fast-matmul flag">
- Observed:    <what broke, e.g. "layernorm rel diff 3e-1 at module layer">
- Conclusion:  <why it was rejected or what to try next>
- Owner:       <handle>
```
