# Environment And Preflight

Use this checklist before interpreting performance. A fast benchmark on an accidental fallback backend is not useful.

## Execution Topology

Run MUSA probes and profiler commands in the target Linux host or container that owns the GPU. Treat the path used to reach that environment as an interchangeable adapter:

- direct local shell;
- SSH from Linux, macOS, or Windows;
- Slurm or another batch scheduler;
- Kubernetes or a container orchestrator;
- an IDE remote extension;
- a CI runner.

Do not embed client-specific quoting, credentials, jump-host menus, or scheduler directives in the core performance workflow. Put transport and launch adapters in project-local scripts, then make the final target-side command and environment identical across entry methods.

## Version Snapshot

Record the host driver, container image digest, MUSA SDK, Torch MUSA, Python, PyTorch, muDNN, muBLAS, MCCL, attention package, Moore Perf System, and Moore Perf Compute versions.

Start with:

```bash
mthreads-gmi
mthreads-gmi -L
mcc --version
mcu --version
msys --version
python scripts/musa_env_report.py --output environment.json
```

Treat host and container software as one compatibility matrix. A package visible on the host may be absent inside the container, and a Python wheel may load against an incompatible driver or runtime.

## Device Visibility

Set the MUSA variable explicitly:

```bash
export MUSA_VISIBLE_DEVICES=0,1
```

Set compatibility aliases only when the launcher or migrated code expects them:

```bash
export CUDA_VISIBLE_DEVICES=0,1
export MTHREADS_VISIBLE_DEVICES=0,1
```

Verify the result inside the final process or container:

```python
import torch

print(torch.musa.is_available())
print(torch.musa.device_count())
for index in range(torch.musa.device_count()):
    print(index, torch.musa.get_device_properties(index))
```

Do not assume `MTHREADS_VISIBLE_DEVICES` alone constrains Torch MUSA in every release.

## Functional Smoke Test

Test one allocation, one BF16 GEMM, one backward pass, and synchronization before launching a long job. Test the exact attention backend separately when training depends on FA2 or another extension.

For distributed training, add a two-rank all-reduce and barrier test. Verify:

- unique global rank, local rank, and device binding;
- consistent code, container, libraries, and network interfaces across nodes;
- reachable rendezvous address and unused port;
- MCCL initialization and one collective before model construction;
- no unrelated process occupying a participating GPU.

Scale from one device to one node, then two nodes, then the full allocation. A per-node local-rank failure often indicates device, process, driver, or node health rather than model math.

## Runtime And Container Rules

- Source the project runtime setup inside the same shell that launches training.
- Prefer an immutable container tag plus digest for benchmark records.
- Mount source, data, checkpoints, reports, and caches explicitly.
- Verify FA2 and other native extensions inside the container rather than in the host Python environment.
- Use the site's scheduler or a persistent session plus explicit log files for long runs, but benchmark without terminal rendering or verbose debug logging.

## Version-Specific Failure Patterns

Treat these as hypotheses to reproduce, not universal MUSA limitations:

- Some muDNN releases fail on selected `torch.where` paths with a ternary-call runtime error. Test logically equivalent mask assignment and compare results.
- Some operators reject tensors with more than eight dimensions. Identify the exact operator and kernel before reshaping or flattening.
- A BF16 tensor combined with a Python scalar may promote unexpectedly in standalone probes. Print dtypes and cast deliberately before blaming the target kernel.
- Native extensions exposed through a Python capsule can graph-break or fail FakeTensor tracing under `torch.compile`. A correct integration may require a registered custom op with schema, fake/meta implementation, and autograd.
- CUDA compatibility aliases can hide a fallback or unsupported path. Verify the logged attention, GEMM, and distributed backends.

## Public Reporting

Remove hostnames, IP addresses, account names, private registry URLs, tokens, dataset paths, customer model names, and proprietary report payloads. Keep hardware model, public software versions, sanitized commands, tensor shapes, kernel names, and aggregate measurements when licensing permits.
