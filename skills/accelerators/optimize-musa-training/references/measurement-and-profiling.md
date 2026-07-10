# Measurement And Profiling

## Name The FLOP Metric

Use one of these labels:

- **Model MFU**: useful algorithm/model FLOPs divided by device peak FLOPs. Exclude recomputation and implementation overhead.
- **Executed HFU**: all FLOPs actually executed, including activation recomputation and redundant implementation work, divided by peak.
- **Profiler-attributed utilization**: FLOPs reported by a profiler divided by peak. Use this label when operator coverage is incomplete or uncertain.

For per-device FLOPs per optimizer step:

\[
U = \frac{F_{device,step}}{t_{step} C_{peak}}
\]

For global FLOPs per step across \(N\) devices:

\[
U = \frac{F_{global,step}}{N t_{step} C_{peak}}
\]

Report the precision and whether the peak is dense or sparse. Verify the peak for the exact GPU SKU instead of copying a value from another card.

## Stable Timing

- Measure wall time without a profiler.
- Exclude import, compilation, autotuning, allocator growth, dataloader startup, epoch boundaries, checkpointing, and validation.
- Report mean, median, standard deviation, p90, min, max, and included step numbers.
- Record clocks, temperature, competing GPU processes, and power state when available.
- Repeat A/B and B/A order when the expected gain is small.

Pair profiler FLOPs with the equivalent non-profiled steady time. Do not divide profiler FLOPs by a profiler-slowed step and compare that result to an unprofiled baseline.

## Framework Layer

Instrument at least:

- data wait and host preprocessing;
- host-to-device copy;
- model preprocessing and embedding;
- forward by block family;
- backward and activation recomputation;
- gradient clipping and finite checks;
- optimizer and scheduler;
- collectives and rank barriers;
- logging, metric reductions, checkpointing, and validation.

Use version-appropriate Torch MUSA profiler activities. Audit which operations receive FLOP counts; `with_flops=True` is not proof of complete model coverage.

## Moore Perf System

Use MSYS for system-wide timing and attribution:

```bash
msys profile --trace=musa,osrt -o run.msys-rep <application> <args>
msys stats \
  --report musa_api_sum,musa_gpu_kern_sum,musa_kern_exec_sum \
  --format csv \
  --output <stats-dir> \
  run.msys-rep
msys analyze --format json run.msys-rep
```

Reduce report size with a delayed or API-controlled capture. Raise the OS runtime threshold when short calls create an oversized report. Use node-level graph tracing only when its extra overhead is justified.

Inspect:

- kernel launch count and aggregate host API time;
- device synchronization and stream/event waits;
- H2D/D2H copies, allocation, memset, and host allocation;
- CPU gaps before launches;
- overlap between compute and communication;
- queue time versus actual collective kernel duration;
- rank-to-rank skew and the slowest rank;
- repeated small kernels and graph/runtime metadata work.

A large collective API duration can be queue or wait time. Confirm the MCCL kernel duration before concluding that the network is the bottleneck.

## Moore Perf Compute

Use MCU after MSYS identifies a small hot segment:

```bash
mcu --version
mcu -o hot-kernel.mcu-rep -k regex:"<kernel-pattern>" <microbenchmark>
```

MCU exposes:

- LaunchStats for launch geometry, occupancy, and register use;
- MemoryWorkloadAnalysis for access patterns, bandwidth, and memory-pipeline pressure;
- SpeedOfLight for compute and memory throughput relative to hardware limits;
- Roofline position for compute-, memory-, or latency-bound interpretation.

MCU uses replay and serialized execution to collect counters. Keep captures deterministic, single-purpose, and small. Use MCU durations to compare the same isolated kernel configuration, not as training step time.

For a large application:

1. reproduce one operation in a microbenchmark with the real dtype and shapes;
2. filter by an observed kernel name;
3. capture one device and a few launches;
4. save the exact invocation and tensor layout beside the report;
5. compare counters and wall time against the same unprofiled microbenchmark.

## Interpreting Evidence

| Observation | Likely class | Next check |
| --- | --- | --- |
| High compute, low memory | Compute-bound | Tensor-core path, FLOPs, instruction mix |
| High memory/DDR, low compute | Memory-bound | Extra materialization, layout, coalescing, fusion |
| Low compute and low memory | Latency/occupancy-bound | Registers, occupancy, launch count, dependencies |
| Many short kernels and CPU gaps | Launch-bound | Compile/fusion, cached metadata, host sync |
| H2D/D2H or `to/copy` in the hot path | Transfer-bound | Placement, pinning, prefetch, scalar reads |
| Long collective queue, short kernel | Rank skew/scheduling | Per-rank phase timing and bucket equality |

Moore SpeedOfLight `Compute(MP)` and training MFU use different denominators and scopes. Use the former to diagnose a kernel and the latter to summarize workload-level efficiency.

## Public Sources

- Moore Perf Tools: https://docs.mthreads.com/mooreperf/mooreperf-doc-online/
- Moore Perf Compute: https://docs.mthreads.com/mooreperf/mooreperf-doc-online/moore_perf_compute/
- Moore Perf System: https://docs.mthreads.com/mooreperf/mooreperf-doc-online/moore_perf_system/
- MUSA performance tuning: https://docs.mthreads.com/musa-sdk/musa-sdk-doc-online/programming_guide/performance_tuning/
