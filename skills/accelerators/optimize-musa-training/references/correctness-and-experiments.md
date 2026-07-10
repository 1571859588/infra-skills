# Correctness And Experiments

## Freeze The Baseline

Record:

- source commit and uncommitted diff;
- checkpoint checksum;
- sample IDs or synthetic input seed;
- model, optimizer, scheduler, precision, and distributed configuration;
- driver, container, Torch MUSA, native extension, and compiler versions;
- all environment switches that affect kernels or graphs.

Do not compare against a moving baseline.

## Validate In Layers

1. **Operator**: output, input gradients, parameter gradients, strides, dtype, and finite status.
2. **Block**: forward, backward, saved activations, and recomputation.
3. **Model step**: loss, gradient norm, optimizer state, and updated parameters.
4. **Short training**: several identical samples with deterministic seeds where supported.
5. **Production shape matrix**: every supported memory/sequence bucket and batch size.
6. **Distributed**: checkpoint load/save and more than one rank when communication or sharding changed.

Report max and mean absolute difference, relative difference, cosine similarity when useful, and the count of non-finite values. Do not hide BF16 differences behind a single permissive `allclose` result.

Use dtype-aware acceptance criteria based on baseline run-to-run variance. Exact equality is appropriate for metadata caching and pure layout changes; implementation-level norm or attention changes may require a documented numerical envelope.

## Run A Fair A/B Test

- Use the same data order, seed, checkpoint, bucket, batch, accumulation, and number of ranks.
- Keep clocks, competing workloads, logging, profiler state, and checkpoint cadence constant.
- Warm both variants independently.
- Run A/B and B/A to expose thermal, cache, and ordering effects.
- Repeat at least three times when the gain is small.
- Treat independent run means as the statistical samples. Steps from one run are usually autocorrelated and must not be counted as independent trials.
- Compare steady distributions and run-level confidence intervals, not only the best run.
- Include peak allocated and reserved memory.
- Test the real mixed workload after shape-specific microbenchmarks.

For an expected improvement below roughly 1%, require longer runs and more independent repetitions than for a 10% change. Keep it experimental when the interval overlaps zero or the gain is not larger than baseline run-to-run variation.

## Acceptance Checklist

Retain a change only when:

- the implementation is mathematically equivalent or the semantic change was explicitly approved;
- correctness passes at operator, block, and short-training levels;
- the improvement survives order reversal and exceeds normal variance;
- no important bucket, rank count, checkpoint, or memory limit regresses;
- compile and warmup cost is acceptable for the intended run length;
- the full training step confirms the microbenchmark direction;
- the change can be disabled or rolled back cleanly when it depends on a version-specific backend.

Keep a small stable gain if it composes and adds little complexity. Reject a larger microbenchmark gain when end-to-end training is flat or slower.

## Negative-Result Log

For each rejected experiment, record:

```text
hypothesis:
code/config delta:
correctness result:
microbenchmark result:
end-to-end result:
memory result:
decision:
conditions worth retesting:
```

Negative results prevent repeated work and make vendor escalation much stronger.

## Vendor Handoff

Provide only the minimum reproducible package:

- public or synthetic microbenchmark;
- software and hardware versions;
- exact tensor shapes, strides, layouts, and dtype;
- exact kernel names;
- MSYS summary and a narrowly scoped MCU report;
- expected and observed timing/counters;
- correctness comparison;
- one command to reproduce.

Do not send a huge end-to-end report when one isolated kernel reproduces the issue.
