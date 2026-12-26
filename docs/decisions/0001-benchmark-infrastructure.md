# 0001 · Benchmark infrastructure

- **Status:** Accepted. Merged in [PR #6](https://github.com/sciprice/autopricing/pull/6)
- **Date:** 2026-12-13
- **Scope:** Scientific and computational benchmarks for AutoPricing

## Context

AutoPricing has one stdlib-only module that fits a mean and a linear price-only baseline
on a chronological split and projects contribution at caller-supplied prices. It has
no elasticity estimator, no optimizer and no native code. A 112-period fit took
about 30 µs in one indicative local measurement, and no performance bottleneck has
been observed.

SciPrice wants benchmarks that external researchers can trust and reproduce. They must
not depend on paid services. They must separate predictive, causal, decision,
robustness and performance evidence. Timing claims must not rest on single measurements
from shared GitHub-hosted runners.

## Decision

1. **Scientific benchmarks use a small in-repository harness.** It is built on the
   standard library plus `jsonschema` as a development dependency for validating
   results. It generates synthetic data from documented processes with fixed seeds,
   records a SHA-256 hash for each generated series, and writes JSON (with a versioned
   schema) or CSV. The harness, not the method under test, owns the split, the ground
   truth and the scoring references.
2. **Pull requests run the scientific suite as deterministic tests.** Tests assert
   reproducibility, harness integrity and properties derived from each scenario's
   design. Assertions on the observed model performance are regression checks with
   stated justification, not acceptance thresholds chosen after the fact.
3. **Performance work starts with local, repeated measurement.** The next step is a
   [pyperf](https://pyperf.readthedocs.io/) suite (MIT, Python 3.11 or later), which
   runs many worker processes, reports dispersion and compares results with a t-test.
   pytest-benchmark is an acceptable alternative for fixtures that already live in
   pytest. Performance results record hardware, Python build and thread settings.
4. **CI runs performance benchmarks only as smoke tests.** It checks that they execute
   and produce correct outputs, without timing thresholds. This is the pattern NumPy
   uses with `asv --quick`.
5. **Deferred, not rejected:**
   - [Airspeed Velocity](https://asv.readthedocs.io/) (BSD-3-Clause) for historical
     tracking across commits, once there are enough performance-sensitive kernels and
     a stable machine to run it on. asv builds an environment per commit and has no
     official GitHub Action.
   - [CodSpeed](https://codspeed.io/) for optional PR performance reports. Its CPU
     simulation mode avoids runner noise, but it requires a hosted service account and
     token. Its simulation and walltime modes require Python 3.12 or later. The free
     tiers are a service decision and must never be required for local development.
   - [Criterion.rs](https://github.com/criterion-rs/criterion.rs) (Apache-2.0 OR MIT)
     for Rust microbenchmarks if a native kernel is accepted. Divan has had no release
     since April 2025. End-to-end Python-callable benchmarks remain the primary
     evidence, because they include conversion overhead.
6. **External datasets are never committed.** A dataset catalog will record source,
   terms, redistribution rights, version, hashes, schema and identification
   assumptions. Datasets whose terms require registration or restrict use are loaded
   from a user-supplied path after the user obtains them.

## Datasets considered

These notes come from a first review on 2026-12-13. The dataset catalog pull request
must re-verify each item against the owner's current terms. That was done on 2026-12-25, and
[Real-world datasets](../datasets.md) now replaces the terms and plans below.

| Dataset | Use | Terms noted | Plan |
| --- | --- | --- | --- |
| Dominick's Finer Foods (Kilts Center) | Observational weekly prices, quantities, margins | Academic research use only; acknowledgment required | User-supplied files only. The cost field is average acquisition cost, and promotion flags are inconsistent |
| M5 Forecasting Accuracy (Kaggle) | Forecasting and scale, weekly prices | Kaggle competition rules not yet confirmed | User-supplied files until rules are confirmed. No costs and no randomized prices |
| dunnhumby The Complete Journey | Household transactions, promotions | Terms on the source page unclear | User-supplied files. No costs |
| PyBLP example data | Structural demand and substitution | PyBLP is MIT. Data terms not stated | Estimator validation only. Nevo's cereal data are described as fake |
| UCI Online Retail II | Transaction prices and quantities | CC BY 4.0 | Candidate for automated download with a pinned hash |

No open benchmark suite with known price elasticities was found in this review.

## Consequences

- Contributors can run every benchmark with `uv sync --locked` and no account.
- The suite can grow by adding scenarios, metrics or baselines without new services.
- No historical performance dashboard exists until a stable runner is available.
- Benchmark code is outside the wheel. Tests depend on the repository checkout.

## Revisit when

- A computational kernel shows a measured bottleneck on representative workloads.
- A second implementation of the same task becomes available for comparison.
- SciPrice decides whether to accept a hosted benchmarking service.
