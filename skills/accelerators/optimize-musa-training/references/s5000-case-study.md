# S5000 Low-Batch Training Case Study

This sanitized case documents transferable findings from an eight-device BF16 DiT training workload with mixed context buckets. It is evidence, not a universal default.

## Hardware Context

The tested S5000/PH100 device reported:

- 60 MPs and warp size 32;
- approximately 80 GiB global memory;
- 192 KiB shared memory per MP and per block;
- 131072 32-bit registers per MP;
- 60 MiB L2 and 50 MiB maximum persisting L2;
- approximately 1600 GB/s reported framebuffer bandwidth.

The operator supplied 500 TFLOPS/device as the dense BF16 peak denominator. Verify the official peak for the exact SKU before reusing that value.

## Workload

- eight devices with FSDP2;
- BF16, FA2 varlen, `torch.compile`, and activation checkpointing;
- no CPU offload and no FSDP reshard in the retained throughput configuration;
- memory/context buckets 32, 64, 128, 256, and 512;
- batch/device 2 for buckets 32-256 and 1 for bucket 512.

Profiler-attributed FLOPs paired with non-profiled steady timing produced:

| Bucket | Batch/device | Step time | TFLOPS/device | Utilization |
| ---: | ---: | ---: | ---: | ---: |
| 32 | 2 | 1.696 s | 163.71 | 32.74% |
| 64 | 2 | 2.451 s | 168.39 | 33.68% |
| 128 | 2 | 4.102 s | 166.44 | 33.29% |
| 256 | 2 | 7.637 s | 160.15 | 32.03% |
| 512 | 1 | 9.341 s | 123.53 | 24.71% |

The mixed workload reached approximately 158.31 TFLOPS/device or 31.66% against the supplied peak. The largest gap appeared in the low-batch 512 bucket.

## Retained Improvements

- FA2 varlen replaced SDPA and materially improved speed and memory use.
- Compiling the repeated DiT block with an autotuning mode improved steady state, with roughly two minutes of first-step compile/autotune cost.
- `torch.nn.functional.rms_norm` improved the 512 bucket by approximately 1.7-1.9% versus the local hand-written path; BF16 differences were characterized separately.
- Caching repeated FA2 cumulative sequence metadata produced a repeatable gain around 0.3%.
- Compiling the RoPE helper produced a tiny positive result around 0.1%.
- Reducing metric synchronization frequency produced a small mathematically neutral gain.
- One dataloader worker was faster than larger worker counts for this cached dataset.

## System And Kernel Findings

System profiling showed FA2 forward/backward and GEMM as the compute body, with a long tail of fill, reduction, pointwise, copy, launch, synchronization, and communication queue work.

Representative MCU observations included:

- FA2 backward vendor kernel around 166 us with low reported Compute(MP) and modest memory/DDR utilization;
- FA2 forward vendor kernel around 56 us with similarly low reported utilization;
- one FFN BF16 tensor-core GEMM around 501 us;
- GEMM-adjacent cast/reduction kernels reaching high DDR utilization.

Standalone GEMMs achieved moderate-to-good peak fractions, while complete low-batch training remained much lower. This pointed to FA2, recomputation, per-block scheduling, graph/runtime overhead, and long-tail kernels before a hand-written replacement GEMM.

## Rejected Or Experimental Paths

- Runtime packing of three Q/K/V weights was slightly faster in a microbenchmark but about 8% slower in full training because weight concatenation and graph/memory overhead dominated.
- A dense self-attention FA2 path was slightly faster in isolation but unsafe or unstable across the full workload and was not retained.
- Marking a Python-capsule FA2 binding with `allow_in_graph` failed FakeTensor/data-pointer tracing.
- A properly registered opaque FA2 custom op removed the compile graph break and improved an isolated forward/backward probe by about 12%, but an eight-device full-training A/B was about 1% slower. Keep such a path experimental until an end-to-end gain is repeatable.
- Finer FSDP wrapping plus explicit prefetch helped some long buckets but reduced weighted throughput because the short bucket dominated the mixture.
- FSDP reshard saved memory but slowed the configuration that already fit.
- Dense/varlen switches, attention reshape rewrites, modulation view rewrites, and runtime guard removal were flat, noisy, unsafe, or negative.

## Transferable Lessons

1. Optimize the actual bucket mixture, not only the longest sequence.
2. A positive microbenchmark is insufficient when compilation, sharding, recomputation, and memory traffic change the full graph.
3. Small static-metadata and norm improvements can compose, but they cannot close a large MFU gap dominated by vendor attention/GEMM kernels.
4. Kernel-level vendor work requires exact names, shapes, strides, and narrowly scoped MCU reports.
5. Low compute and low memory SpeedOfLight readings suggest latency, occupancy, scheduling, or pipeline inefficiency rather than a simple bandwidth wall.
