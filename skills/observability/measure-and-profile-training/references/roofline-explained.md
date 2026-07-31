# Roofline Explained (hardware-agnostic)

A Roofline plot turns "training is slow" into a specific, actionable diagnosis. It plots
performance (FLOPs/s) against operational intensity (FLOPs per byte moved).

## How to read it

- **X axis:** operational intensity = `FLOPs / bytes transferred` for the kernel/model.
- **Y axis:** attained performance (FLOPs/s).
- The curve is two ceilings joined at a ridge point:
  - A **horizontal ceiling** = peak compute (FLOPs/s).
  - A **diagonal ridge** = peak memory bandwidth (bytes/s) × intensity.
- A point **under the diagonal** is **bandwidth-bound**: moving data, not math, is the
  limit. A point **under the horizontal** but right of the ridge is **compute-bound**.

## Usual conclusions

| Where your point sits | Diagnosis | First thing to try |
| --- | --- | --- |
| Left of ridge (low intensity) | Bandwidth-bound | Fuse ops, increase batch/sequence, use larger tile/K |
| Right of ridge, below ceiling | Compute-bound, low MFU | Check precision, kernel choice, occupancy |
| At/near horizontal ceiling | Near optimal compute | Scale via parallelism / overlap comm |
| Performance drops with device count | Communication-bound | Overlap comm with compute, tune parallel strategy |

## Practice notes

- Compute operational intensity from the *real* working set (activations + weights touched
  per step), not the parameter count alone.
- A single Roofline point is a snapshot; plot several batch sizes / precisions to see
  which knob moves you toward the ceiling.
- Treat vendor "peak" as the upper bound; effective peak (HFU basis) is the realistic one.
