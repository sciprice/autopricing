# 0002 · Python-first native acceleration strategy

- **Status:** Proposed. No native code is accepted by this record
- **Date:** 2026-12-13
- **Scope:** Conditions and design constraints for optional Rust kernels

## Context

AutoPricing's public API is Python and has no runtime dependencies. The package builds
with Hatchling and is managed with uv. Supported Python versions are 3.11 to 3.14.
Profiling has not yet identified a computational bottleneck. Current workloads fit
two closed-form baselines on one product's history.

Rust can help with batch numerical work such as evaluating many candidate prices
across many products, Monte Carlo simulation and bootstrap resampling. It also adds
a compiler toolchain, a binary wheel matrix, supply chain review and a second language
for contributors.

## Proposed direction

1. **Python remains the public API and the reference implementation.** Every native
   kernel must match the pure-Python reference within stated tolerances. Parity tests
   run both implementations.
2. **Native code is optional.** The pure-Python package must work on every supported
   platform. A native backend is selected only when it is installed and importable.
   Results must not depend on which backend ran, beyond documented floating-point
   tolerances.
3. **Prove a kernel before choosing packaging.** The first experiment is time-boxed and
   on a branch. It targets one batch kernel identified by profiling, and it is
   measured end to end from Python, including conversion. It compares the kernel with
   an optimized pure-Python version, and with NumPy where relevant.
4. **Pass batches, not scalars.** Use the buffer protocol (`array.array("d")` or
   `memoryview`) so the stdlib-only API does not require NumPy. PyO3 exposes
   `PyBuffer` under the stable ABI from Python 3.11. Validate format, item size and
   contiguity at the boundary. Return arrays or write into caller-supplied buffers,
   not lists of Python floats.
5. **Errors stay Python errors.** Validate inputs in Rust and return `ValueError`. A Rust
   panic becomes `PanicException`, which derives from `BaseException` and escapes
   `except Exception`.
6. **Concurrency is opt-in.** Release the GIL only for computations long enough to
   benefit. Expose thread counts explicitly, and avoid nested thread pools.

## Packaging options to evaluate

| Option | Benefits | Costs |
| --- | --- | --- |
| Separate `autopricing-native` distribution built with maturin | Main package stays pure Python with Hatchling. Native wheels can ship independently | Two release pipelines and a version compatibility contract |
| Switch the main package to the maturin build backend | One distribution with `autopricing._native` | Every source build needs Rust. Build backend, CI and contributor setup all change |
| Hatchling custom build hook | Keeps Hatchling | Small third-party plugins or custom code to maintain |

If adopted, wheels should cover Linux x86-64 and ARM64 (manylinux and musllinux),
macOS ARM64 and x86-64, and Windows x86-64. A PyO3 `abi3-py311` build would need one
wheel per platform. Free-threaded interpreters cannot load abi3 wheels and need
separate builds. Polars and tokenizers ship abi3 wheels, while pydantic-core and
orjson build per Python version.

## Prerequisites before merging native code

- A profile identifies the kernel and shows a speedup above a threshold stated before
  measurement, on representative batch sizes, including conversion overhead.
- Parity tests cover boundaries, invalid inputs, zero demand and ties.
- A pinned Rust toolchain and minimum supported Rust version, `cargo fmt`, Clippy,
  Rust tests and one advisory and license gate (cargo-deny or cargo-audit) run in CI.
- Wheels are built and installed in clean environments on every target platform.
- SciPrice authorizes the packaging choice and any binary publication.

Rayon, ndarray, nalgebra, Arrow and Polars plugins are deferred until a concrete
requirement needs them.

## Note · batch projection reference (task B3)

`DemandStudy.scenario_batch` and the private `_Model.predict_many` are the pure-Python
reference for batch projection. Their results equal `DemandStudy.scenarios` bit for bit.
For float prices and a float unit cost, native parity for projections is therefore
exact, not tolerance-based. A native kernel must evaluate `intercept + slope × price`,
then the zero floor, then `(price − unit_cost) × units`, in that order, in IEEE double
precision. It must not use fused multiply-add or floating-point contraction. Integer
inputs follow Python's mixed arithmetic. For example, an integer price minus an integer
cost is exact before it is converted. A native kernel must match that or convert inputs
at the boundary and document the difference. Following SciPrice's lists-only decision,
`ScenarioBatch` holds tuples: projected units and contributions are floats, and prices
are the caller's values unchanged. Point 4's preference for arrays or buffers remains
open for B4. B4 must measure tuple conversion end to end, or propose an array-backed
result type through API review.
