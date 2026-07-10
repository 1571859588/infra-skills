# Optimization Playbook

Choose work from measured evidence. Do not start with custom kernels merely because they are interesting.

## Attention And FA2

1. Verify the actual backend in logs and fail loudly if the expected optimized backend is unavailable.
2. Record batch, query/key lengths, heads, head dimension, causal mode, packed/varlen metadata, dropout, and dtype.
3. Separate self-attention and cross-attention probes when they use different shapes.
4. Compare dense and varlen paths only when both preserve semantics and layout.
5. Cache static sequence metadata such as cumulative lengths when shapes repeat.
6. Treat a Python capsule graph break as an integration issue. Register an opaque custom op only with a correct schema, fake/meta behavior, output strides, and autograd.
7. Validate a custom wrapper in full training. Removing a graph break can improve an isolated operation yet fail to improve the complete step because the underlying vendor kernels are unchanged.
8. Send exact kernel names, tensor shapes, strides, dtype, MCU reports, and reproduction commands to the vendor when the hot work already runs in vendor assembly.

Do not enable a long-sequence-only backend dynamically inside one shared compiled wrapper without checking graph specialization, cross-attention behavior, and every supported bucket.

## GEMM And Projection Paths

- Confirm BF16/FP16 tensor-core kernels and compatible dimensions before replacing GEMM.
- Measure GEMM together with adjacent cast, transpose, reduction, split, and epilogue kernels.
- Prefer vendor muBLAS/muBLASLt algorithm selection or official tuning interfaces when available.
- Do not concatenate trainable Q/K/V weights at runtime merely to reduce launch count. The weight materialization and graph traffic can exceed the saved launches.
- Consider a packed projection only when weights can be stored or updated in packed form without changing checkpoint and optimizer semantics.
- Write a custom GEMM only after MCU shows the vendor kernel is materially below attainable performance for the exact shape and the surrounding work is not dominant.

## `torch.compile`

- Compile the repeated hot block before attempting whole-program compilation.
- Use a conservative mode for smoke tests and an autotuning mode for long runs when compile cost amortizes.
- Exclude compile steps from steady timing.
- Count graphs and recompilations across variable buckets.
- Inspect native extensions, data-dependent control flow, scalar extraction, and dynamic shape guards as graph-break sources.
- Re-run numerical and checkpoint tests after compiler mode changes.

## Launch, Fill, Reduction, And Synchronization

- Cache repeated static tensors and metadata by device, dtype, and shape.
- Move random scalar selection to the host only when it removes a device-to-host synchronization and preserves reproducibility.
- Avoid `.item()`, `.cpu()`, implicit printing, and per-step logging in the hot path.
- Reduce metric synchronization frequency when mathematically neutral and operationally acceptable.
- Fuse pointwise/reduction work only after attributing its source. A hot fill kernel may originate in a compiler/runtime graph path rather than a model-side `fill_` call.
- Use compile-generated fusion before maintaining a custom kernel for small pointwise operations.

## Memory And Activation Materialization

- Compare hot activation size against LLC. If it exceeds LLC, assume whole-tensor cat/split/copy/pointwise operations generate real memory traffic.
- Prefer views over copies only after verifying the compiler and backend preserve the view.
- Use activation checkpointing to fit the intended batch, then tune recomputation against step time. More recomputation is not automatically better.
- Avoid CPU offload when the objective is throughput unless memory capacity leaves no alternative.
- Enable FSDP reshard only when the saved memory unlocks a faster configuration; otherwise include its communication cost.
- Record allocated and reserved memory, fragmentation symptoms, and the exact failing allocation.

## Variable-Length Buckets

- Bucket short and long samples instead of padding every sample to the global maximum.
- Give every rank the same bucket and local shape for a distributed step.
- Benchmark every bucket and the real mixture. An optimization that helps the longest bucket can reduce aggregate throughput if short buckets dominate.
- Keep per-bucket batch size and accumulation explicit when calculating weighted throughput.
- Limit compile variants by using a small, deliberate set of static bucket shapes.

## FSDP And MCCL

- Separate collective kernel duration from queue and wait time.
- Add per-rank phase timestamps to find the first divergent rank.
- Compare block-level and finer wrap policies across all buckets, not just one long sequence.
- Treat explicit prefetch distances as an A/B variable; small single-run differences are noise until repeated.
- Keep device binding, rank mapping, network interfaces, and container versions identical across nodes.
- Run a node health matrix when one local rank fails consistently. Do not mask a bad node by changing model math.

## Input Pipeline And Cached Features

Optimize the dataloader only when framework or system evidence shows GPU starvation:

- precompute expensive deterministic encodings once;
- store compact indices into shared latent or feature caches when random I/O is cheaper than duplicating large tensors in every sample;
- benchmark cache construction time, file count, metadata lookup, shard read amplification, and training read throughput separately;
- sweep worker count and prefetch depth instead of assuming more workers are faster;
- verify target and conditioning features are not redundantly encoded;
- avoid millions of tiny files when a well-indexed shard provides better metadata and I/O behavior.

## Priority Order

For low-batch training, prioritize:

1. optimized attention and GEMM backend selection;
2. compile graph integrity and repeated hot-block compilation;
3. large activation materialization and memory traffic;
4. launch, reduction, and synchronization long tails;
5. rank skew and collective scheduling;
6. dataloader and host-side work;
7. minor Python cleanup.

Reverse this order only when measurements point elsewhere.
