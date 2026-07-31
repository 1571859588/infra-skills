# Measurement Method (hardware-agnostic)

How to turn a training run into a defensible utilization number. Vendor profilers are
examples you can swap; the protocol is what matters.

## Definitions

- **MFU (Model FLOPs Utilization)** = `achieved_FLOPs / theoretical_peak_FLOPs`.
  - `achieved_FLOPs` per step ≈ `model_flops_per_token * batch_tokens / step_time`
    (forward+backward; usually ~2× the forward FLOPs estimate, plus a small optimizer
    term — be consistent about which convention you use and state it).
  - `theoretical_peak_FLOPs` = vendor peak for the precision (e.g. bf16 matrix-unit
    peak), not the scalar-ALU peak.
- **HFU (Hardware FLOPs Utilization)** = `achieved_FLOPs / effective_peak_FLOPs`, where
  effective peak accounts for shape penalties (TensorCore/matrix-unit efficiency depends
  on M,N,K alignment). HFU is the honest ceiling for *this* kernel shape; MFU at HFU = 1
  is the best you can do without changing shapes.

Use MFU to compare against marketing peak; use HFU to know how much headroom is "free"
vs blocked by your tensor shapes.

## Stable timing protocol

1. Warm up ≥ 10 steps so caches, JIT, and allocator settle.
2. Time ≥ 50–100 steps; report **median** step time and the spread (p5–p95 or std),
   never a single step.
3. Hold batch size, precision, and data pipeline constant; dataloader stalls masquerade
   as compute time — preload or pin memory.
4. Fix device count and topology; utilization is not comparable across different
   parallelism configs.

## What the number does NOT mean

- MFU alone does not locate the bottleneck. A 40% MFU can be compute-bound (good) or
  bandwidth-bound (fixable). Pair it with a Roofline read.
- Throughput (tokens/s) is what users feel; MFU is a diagnostic. Report both.
- Cross-precision or cross-model MFU comparisons are only valid with the same
  `model_flops` convention.
