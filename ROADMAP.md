# AutoPricing roadmap

## Repository foundation and engineering hardening

**Goal.** Make SciPrice's existing demand workflow reproducible, reviewable and safe
to maintain before expanding pricing functionality. P0 covers review and security
controls, P1 covers verification and participation, and P2 covers later operations.
The headings below are proposed issue titles. Open an issue when coordination or a
decision needs a durable discussion. Link existing work instead of creating duplicates.

### Audit of main at a5e299b · 2026-12-13

- [PR #1](https://github.com/sciprice/autopricing/pull/1) established the
  dependency-free Python API, Hatchling builds, uv lock, tests, MkDocs, issue forms,
  community policies and CI. [PR #2](https://github.com/sciprice/autopricing/pull/2)
  fixed constant-price eligibility. The single chronological holdout and bounded
  scenarios remain the scientific baseline. See [methodology](docs/methodology.md).
- CI uses read-only pull requests, disabled checkout credential persistence and
  SHA-pinned actions. It tests Python 3.11–3.14 and runs Ruff, strict MkDocs,
  distribution builds, Twine and an isolated installed-wheel example. The Pages
  workflow requires manual dispatch on main. Pages and Discussions were off.
- GitHub reported an active dependency graph, zero open Dependabot alerts,
  security updates, private reporting, secret scanning, push protection and weekly
  default CodeQL for Python and Actions. The workflow token defaults to read and
  cannot approve PRs. All actions are allowed and SHA pinning is voluntary.
  Main was unprotected. No repository rulesets were present.
- No project license, citation, dependency review workflow, coverage baseline,
  type checks, workflow lint job, publication workflow or Scorecard workflow was
  present. Dependency license compatibility remains unassessed. The GitHub issue
  and milestone lists were empty. This file tracks the proposed milestone.

### P0 · Make review workable with one maintainer

- **Objective and gap.** Keep review accountable when the only maintainer authors a PR.
  The original policy requires another maintainer for every change.
- **Scope and dependencies.** Use verified write access to assign ownership, document
  founder and external review paths, and persist engineering instructions and review evidence.
- **Acceptance.** A founder can record self-review after green checks. External and bot
  PRs require maintainer approval. New commits trigger renewed review.
- **Tests.** Validate CODEOWNERS with GitHub, compare required names with live CI,
  and walk through founder, external and dependency PRs.
- **Decision and progress.** Proposed for founder review in this checkpoint. Revisit
  independent approval requirements when a second maintainer joins.

### P0 · Protect main and verify the review process

- **Objective and gap.** Prevent unchecked pushes to the currently unprotected branch.
- **Scope and dependencies.** After policy adoption and founder authorization, in
  Settings → Rules → Rulesets → New branch ruleset target the default branch,
  require a PR with zero mandatory approvals, require status checks listed in
  [governance](GOVERNANCE.md), block force pushes and restrict deletion.
  Leave mandatory code owner approval off while there is one maintainer.
- **Acceptance.** Activate the ruleset with no routine bypass. Only the founder has
  merge access during this phase. External approval remains a manual responsibility.
- **Tests.** Inspect effective rules via GitHub and verify pending checks block the
  next real PR. Confirm a passing founder PR can proceed after recorded review.
- **Decision.** Founder authorizes activation and reviews access before adding writers.

### P0 · Separate major action upgrades and document dependency triage

- **Objective and gap.** Weekly uv and Actions schedules each cap open version PRs
  at five. Only uv restricts grouping to minor and patch versions.
  [PR #3](https://github.com/sciprice/autopricing/pull/3) combined multiple major
  upgrades. [PR #4](https://github.com/sciprice/autopricing/pull/4) isolated Twine 7. Both merged during the audit.
- **Scope and dependencies.** Limit the Actions group to minor and patch updates.
  Review release notes, upstream SHAs, permissions, direct and transitive changes,
  license changes and lock diffs. Triage alerts privately by exposure and severity,
  verify the fix, and document any dismissal rationale in GitHub.
- **Acceptance.** Major upgrades can be reviewed separately, automatic merging stays
  off and maintainers have a repeatable review procedure.
- **Tests.** Validate the config on GitHub's next scheduled run, check uv lock
  consistency, test all supported interpreters and run packaging and workflow checks.
- **Decision.** Confirm separate major reviews for future Actions updates.
- **Progress (2026-12-23).** The Actions group is limited to minor and patch updates, so
  each major upgrade gets its own PR.

### P0 · Add dependency review to pull requests

- **Objective and gap.** Catch newly introduced vulnerabilities and inspect dependency
  licenses before merge. Graph and alert coverage alone leave a review gap.
- **Scope and dependencies.** Use GitHub's dependency graph and a SHA-pinned read-only
  dependency review job. Inventory uv, build and Actions dependencies, including unknown
  licenses. Distinguish distributed components from development tools.
- **Acceptance.** Report vulnerable changes, unresolved metadata and license exceptions
  for review. Document the approved severity cutoff and exception expiry.
- **Tests.** Compare existing dependency PR diffs with graph results, check a no-change
  PR and verify fork permissions before requiring the job.
- **Decision.** Founder selects severity and licensing rules after inventory review.
- **Progress (2026-12-23).** A read-only dependency review job fails on new
  vulnerabilities of moderate severity or higher, as a proposed cutoff. It is not a
  required check yet.
- **Progress (2026-12-24).** [Decision 0003](docs/decisions/0003-dependency-policy.md)
  holds the license inventory and proposes the severity cutoff, license list and exception
  rules. No license is unknown. The job is still not a required check.

### P1 · Authorize licensing and open code contributions

- **Objective and gap.** Clear the current license and external code intake hold.
- **Scope and dependencies.** After explicit founder approval, add the official Apache
  License 2.0 text, SPDX metadata and distribution license files, README, contribution
  terms, citation metadata and accurate author credits. Review third-party notices.
- **Acceptance.** License and inbound terms agree in source, docs and both distributions.
  Publish contribution instructions without adding a CLA or copyright transfer.
- **Tests.** Check official text, validate CITATION.cff, inspect built archives and
  metadata, run Twine and install the wheel in isolation.
- **Decision.** Founder confirms license, attribution, contribution terms and opening date.
- **Progress (2026-12-13).** SciPrice chose the Apache License 2.0. The official text,
  SPDX metadata, license files in both distributions, README, contribution terms and
  CITATION.cff merged in [PR #12](https://github.com/sciprice/autopricing/pull/12).
  Authors remain credited as SciPrice. The package has no runtime dependencies and vendors
  no third-party code, so no NOTICE file is needed yet.

### P1 · Measure coverage and close meaningful gaps

- **Objective and gap.** The existing tests lack a measured coverage baseline.
- **Scope and dependencies.** Add pytest-cov to the uv dev group, lock it, measure
  package line and branch coverage and publish a terminal report in one CI job.
- **Acceptance.** Record the baseline before enforcing a floor. Target at least 80%
  initially and progress toward 90% with meaningful tests.
- **Tests.** Confirm unimported modules count, inspect missed paths and compare
  clean local and CI runs with the same interpreter.
- **Decision.** Maintainer selects the metric and threshold after baseline review.
- **Progress (2026-12-23).** The `Lint, docs, and distributions` job reports line and
  branch coverage. The baseline on main at 7898318 was 94% combined.
- **Progress (2026-12-24).** Combined coverage is 98%, and the same job now fails below 90%,
  as a proposed floor. The three uncovered lines are guards against numeric failures.

### P1 · Verify demand recovery and numerical invariants

- **Objective and gap.** Extend hand-calculated tests to noisy data and edge cases.
- **Scope and dependencies.** Use the existing API and scientific standards in
  [AGENTS.md](AGENTS.md). Add Hypothesis via uv where generated inputs improve coverage.
- **Acceptance.** Recover known demand within justified tolerances, report the mean
  benchmark, isolate future observations and verify price bounds and contribution.
- **Tests.** Exercise repeated and nearly equal prices, zero sales, invalid numbers,
  changing units and perturbed holdouts across supported Python versions.
- **Decision.** Agree tolerances before observing test outcomes. Proposed changes to
  model eligibility need separate scientific review.
- **Progress (2026-12-23).** Hypothesis properties compare each study with exact rational
  arithmetic, for prices from 0.01 to 100 in cents and up to 1,000,000 units. They also
  check that future periods change only the test scores, that scenarios respect the price
  bounds, and that changing units rescales results exactly. Ten seeded noisy histories
  recover the true demand within sampling error. The relative tolerance of 1e-9 follows
  from a rounding-error argument recorded in the test.
- **Known limit.** Prices that differ only in the last few binary digits make the
  regression ill-conditioned. In a local fuzz run, prices near 10 that were 1e-9 apart
  gave errors up to 1e-6 of peak units, and prices 2e-15 apart up to 0.56. Real price
  steps are far larger, so no eligibility rule was added.

### P1 · Check types and workflows locally and in CI

- **Objective and gap.** Ruff and pytest leave typing and workflow semantics unchecked.
- **Scope and dependencies.** Stage mypy on the package, then pinned actionlint on
  workflows, then optional pre-commit hooks reusing the same commands. Keep uv as
  the Python toolchain and preserve existing CI jobs.
- **Acceptance.** Document reproducible commands and check names for each increment.
  No additional runtime dependencies or duplicate linters.
- **Tests.** Verify a clean checkout, demonstrate failures on temporary invalid inputs,
  and run the existing matrix and installed-wheel smoke test.
- **Decision.** Review type strictness and CI cost before requiring each new check.
- **Progress (2026-12-23).** mypy checks the package in strict mode, the package ships
  `py.typed`, and a checksum-pinned actionlint checks workflows. Both run inside the
  existing required job. Dependabot does not update the actionlint pin. Pre-commit hooks
  are not planned until a contributor asks for them.

### P1 · Publish verified documentation and improve onboarding

- **Objective and gap.** The configured documentation URL has no live Pages site.
  Existing forms cover bugs and proposals but lack structured research evidence.
- **Scope and dependencies.** Improve setup, architecture and methodology guides,
  link the roadmap, and request seeds, baselines and split dates on research reports.
  After approval select Settings → Pages → Build and deployment → Source → GitHub
  Actions. Restrict the github-pages environment to main and dispatch the existing
  documentation workflow from main.
- **Acceptance.** Verify https://sciprice.github.io/autopricing/ and navigation.
  Add only badges backed by live services or tested capabilities.
- **Tests.** Repeat onboarding from a clean checkout, build strictly, inspect links,
  and confirm PRs cannot publish.
- **Progress (2026-12-13).** Pages uses GitHub Actions as its source, the github-pages
  environment allows only main, and a manual run from main published the site, which
  returned HTTP 200. The workflow now also deploys automatically when documentation,
  source, package configuration or the workflow itself changes on main.
- **Decision.** Founder approves publication. If useful, enable Discussions for Q&A,
  Research and Ideas, with a Project moving real work through Backlog, Ready,
  In progress, Review and Done.

### P2 · Assess supply chain controls before release

- **Objective and gap.** Establish release readiness while publication and Scorecard
  remain unconfigured.
- **Scope and dependencies.** After license and dependency review, assess OpenSSF
  Scorecard locally, review action trust and pinning, confirm PyPI name control,
  and design an isolated protected release job with trusted publishing.
- **Acceptance.** Record findings and owners. Limit identity tokens to authorized
  publication jobs. Keep credentials out of PRs and avoid long-lived upload tokens.
- **Tests.** Rehearse artifact verification without upload, check fork and tag
  permissions, and review provenance and recovery steps.
- **Decision.** Founder separately authorizes any privileged settings, public reporting,
  release environment and actual publication. Under Settings → Actions → General,
  evaluate requiring full SHA pins after checking compatibility with existing workflows.
- **Progress (2026-12-23).** [RELEASING.md](RELEASING.md) and a release workflow with
  trusted publishing are in place. The workflow publishes only from a `v*` tag on main,
  through a `pypi` environment that the founder still has to create and protect. A manual
  run builds and tests without publishing. PyPI returned 404 for `autopricing`, so the name
  appeared free on this date. Scorecard has not been assessed. CI and releases build with
  the hatchling version in `uv.lock`, so a release uses the build tool that CI tested.
  0.1.0 was built before this change.
- **Release (2026-12-23).** [AutoPricing 0.1.0](https://pypi.org/project/autopricing/0.1.0/)
  is on PyPI, published through the protected environment after founder approval. The PyPI
  files match the inspected build by SHA-256 and carry provenance attestations. Installed
  from PyPI on Python 3.11–3.14, the package reproduces the README quickstart.

## Benchmarking, performance and presentation

**Goal.** Make AutoPricing's evidence reproducible and inspectable before adding new
methods or native code. Three tracks run alongside the hardening work above. Each task
below is one reviewable pull request unless noted. Status reflects evidence in the
repository, not intent.

### Audit of main at a7cd25b · 2026-12-13

- The package exposes `Observation`, `Scenario`, `DemandStudy` and `fit_demand` from one
  stdlib-only module. There is no elasticity estimator, optimizer, batch API, benchmark
  suite, profiling evidence or native code. A 112-period fit took about 30 µs in one indicative local timing.
- The documentation site returned HTTP 404 and Pages was not configured. No license
  file exists yet. Both block public benchmark pages and README license claims.
- Research notes for tools, datasets and Rust packaging are summarized in
  [decision 0001](docs/decisions/0001-benchmark-infrastructure.md) and
  [decision 0002](docs/decisions/0002-native-acceleration-strategy.md).

### Findings from the first synthetic benchmark run

Local run on 2026-12-13 with 20 seeds, uncommitted tree based on a7cd25b. Synthetic
data only. Reproduce with `uv run --locked python -m benchmarks.run --seeds 20`.

- In `linear-randomized`, which is well specified for the linear baseline, the 14-period
  validation block selected the mean in 8 of 20 seeds. Single-holdout selection is
  noisy at this sample size. Rolling-origin evaluation is the documented extension.
- In `linear-confounded`, the median test MAE (3.77) was below the interventional
  oracle (6.01), while the median price-response error rose to 5.74 units per day
  from 1.10 in the randomized case. Held-out accuracy did not validate the price response.
- In `constant-training-price`, only the mean was eligible, as designed. Scenario
  projections stayed flat, but `scenarios` still accepts prices across the
  validation-widened range without signaling that no price response was estimated.
- `DemandStudy` offers predictions only inside the fitted price range, so RMSE and
  other per-period metrics cannot yet be computed for every test period.

### Findings from the first baseline comparison

Local run on 2026-12-13 at commit f44d224 with a clean tree, CPython 3.14.6 on macOS
arm64, 20 seeds. Synthetic data only. Reproduce with
`uv run --locked python -m benchmarks.run --seeds 20`. The figures are medians. Each
paired count gives the number of seeds in which log-log OLS or AutoPricing had the lower
error.

- **Unfavorable to AutoPricing:**
  - `constant-elasticity-randomized`: AutoPricing always selected the linear model.
    Response error was 19.1 against 1.35 for log-log OLS, which was lower in 20 of 20
    seeds. Grid regret was 33.2 against 0, with log-log OLS lower in 20 of 20 seeds.
    Log-log OLS is correctly specified for this curve, and its median elasticity was
    −2.55 against the true −2.5.
  - `constant-training-price`: AutoPricing selected the mean in every seed. Response
    error was 2.41 against 1.10, with log-log OLS lower in 18 of 20 seeds. This is
    partly a protocol difference: log-log OLS fits the whole history, including the
    validation periods, where prices vary. AutoPricing covered the whole test block in
    only 7 of 20 seeds, so 13 test comparisons are unpaired.
- **Unfavorable to the baseline:**
  - `intermittent-randomized`: log-log OLS dropped a median of 31.5 zero-unit periods.
    Its response error was 0.541 against 0.145, with AutoPricing lower in 19 of 20
    seeds. Its median elasticity of −0.52 is inelastic, which pushes the chosen price to
    the top of the grid. Relative regret was 0.40 against 0.05.
- **Both wrong under confounding:** in `linear-confounded`, log-log OLS estimated a
  positive elasticity of +1.28 (median), the wrong sign. Response errors were 5.74 for
  AutoPricing and 5.82 for log-log OLS, and both chose the same grid price in all 20
  seeds.
- **Close in the well-specified linear case:** in `linear-randomized`, response error was
  1.10 against 1.05, with each method lower in 10 of 20 seeds.
- **Next:** a Poisson pseudo-maximum-likelihood baseline that keeps zero-unit periods.
  It is implemented as A3b; see the next section.

### Findings from the Poisson pseudo-maximum-likelihood baseline

Local run on 2026-12-13 at commit 670f6b0 with a clean tree, 20 seeds. Synthetic data
only. CPython 3.12.2 and 3.14.6 on macOS arm64 gave identical runs. Reproduce with
`uv run --locked python -m benchmarks.run --seeds 20`. The figures are medians. Each
paired count gives the number of seeds in which `ppml` or AutoPricing had the lower
error. `ppml` fitted all 100 runs, in at most 7 Newton iterations.

- **Unfavorable to AutoPricing:**
  - `constant-elasticity-randomized`: response error was 0.845 for `ppml`, 1.35 for
    log-log OLS and 19.1 for AutoPricing, with `ppml` lower in 20 of 20 seeds. Both
    baselines had zero grid regret. The median `ppml` elasticity was −2.53 against the
    true −2.5, and −2.55 for log-log OLS.
  - `constant-training-price`: response error was 1.01 against 2.41, with `ppml` lower in
    18 of 20 seeds. The protocol difference noted for log-log OLS applies here too.
  - `linear-randomized`: response error was 0.898 for `ppml`, 1.10 for AutoPricing and
    1.05 for log-log OLS, with `ppml` lower in 12 of 20 seeds. Grid regret favored
    AutoPricing, 2.49 against 5.21, lower in 12 seeds against 6, with 2 ties.
- **Unfavorable to the baseline:** in `intermittent-randomized`, `ppml` kept a median of
  31.5 zero-unit periods. That cut response error from 0.541 for log-log OLS to 0.157,
  close to AutoPricing's 0.145, which was lower in 13 of 20 seeds. Its elasticity of
  −0.97 is more elastic than log-log OLS's −0.52, but the true curve is linear, with
  an arc elasticity of −1.51 between prices 4 and 10. Relative regret stayed high: 0.385
  for `ppml` and 0.400 for log-log OLS, against 0.051 for AutoPricing, which had lower
  grid regret in 13 seeds against 1, with 6 ties. Keeping zeros fixed the prediction error
  but not the misspecified curve that drives the pricing decision.
- **Wrong sign under confounding:** in `linear-confounded`, the `ppml` elasticity was
  +1.27, like log-log OLS. Response error was 5.83 against 5.74 for AutoPricing, which
  was lower in 11 of 20 seeds, and all methods chose the same grid price in every seed.

### Track A · Scientific benchmarking

| Task | Priority | Depends on | Status |
| --- | --- | --- | --- |
| A1 Benchmark strategy, synthetic ground-truth suite and result schema | P1 | — | Done in [PR #6](https://github.com/sciprice/autopricing/pull/6) |
| A2 Dataset catalog and acquisition instructions | P1 | A1, license decision | Done in [PR #32](https://github.com/sciprice/autopricing/pull/32) |
| A3 Independent baselines through a method interface | P1 | A1 | Done in [PR #11](https://github.com/sciprice/autopricing/pull/11) |
| A3b Poisson pseudo-maximum-likelihood baseline that keeps zero-unit periods | P1 | A3 | Done in [PR #13](https://github.com/sciprice/autopricing/pull/13) |
| A4 Rolling-origin evaluation protocol for benchmarks | P2 | A1 | Done in [PR #29](https://github.com/sciprice/autopricing/pull/29) |
| A5 First real-data adapter (UCI Online Retail II) | P2 | A2 | Review |
| A6 Published benchmark page with traceable results | P2 | A1 | Done in [PR #28](https://github.com/sciprice/autopricing/pull/28) |
| A7 Elasticity and optimization benchmarks | P3 | Matching functionality | Blocked |

- **A1 acceptance.** Five documented scenarios across demand, causal and robustness
  categories. Seeded generation with pinned hashes. The harness verifies reported
  errors, and a schema-validated JSON and CSV output records the environment. Tests
  pass on Python 3.11–3.14. **Risk:** Scenario design could favor current baselines.
  Misspecified and confounded scenarios are included to counter this.
- **A2 acceptance.** `benchmarks/datasets/catalog.yml` records source, terms,
  redistribution, version, hashes, schema, preparation, tasks, limitations and
  identification assumptions for each candidate. Restricted data loads only from a
  user-supplied path. **Risk:** Terms change. Re-verify against the owner's pages.
- **A2 progress (2026-12-25).** The [catalog](docs/datasets.md) covers six datasets, checked
  against their owners' pages. Only Online Retail II has an open license. Its hash and
  columns are recorded from the downloaded file, whose two sheets repeat nine days. M5,
  dunnhumby and Dominick's terms rule out commercial use. **Decision:** whether SciPrice may
  publish results on them.
- **A3 acceptance.** The harness owns splits and scoring for every method. At least one
  independent baseline (for example a log-log OLS) runs on the same data. Unfavorable
  AutoPricing results are reported. **Decision:** Approve any new development
  dependencies, such as NumPy or statsmodels. Approved by SciPrice on 2026-12-13: no new
  development dependencies, because the baseline uses the standard library.
- **A3b acceptance.** The baseline keeps zero-unit periods, declines to fit exactly
  when the estimates do not exist, and matches hand calculations and high-precision
  references. Results are reported against AutoPricing and log-log OLS, including
  unfavorable ones.
- **A4 acceptance.** Results report selection stability across origins. Validation
  sizes are fixed before observing outcomes.
- **A4 progress (2026-12-25).** The [selection stability report](docs/reports/2026-12-selection-stability.md)
  compares one and four origins on 500 new seeds. A 56-day validation block cut the average
  contribution lost and is available in 0.1.0. Rolling selection did not beat it by the margin
  fixed in advance, so it is not proposed for the package.
- **A4 follow-up (2026-12-25).** The [demand drift report](docs/reports/2026-12-demand-drift.md)
  repeats the comparison with changing demand. The longer block helped in four of eight kinds of
  change and hurt in three, mainly when price came to matter less. The advice stays with that
  exception.
- **A4 follow-up (2026-12-25).** The [recent days report](docs/reports/2026-12-recent-days.md)
  compares 98, 56 and 28 days of history. 56 days helped in six of eight kinds of change and
  hurt when demand was steady, so it is advised only after a known change. AutoPricing does not
  detect changes in demand.
- **A5 acceptance.** Download script pins a SHA-256 and documents cleaning, returns and
  cancellations. Results are labeled observational.
- **A5 progress (2026-12-26).** The [real sales report](docs/reports/2026-12-online-retail.md)
  covers 2,912 series. AutoPricing's error was 3.8 points below that of average sales, but the
  median of past sales and both constant-elasticity baselines did better. **Decision:** whether
  to propose a median candidate or a constant-elasticity model for the package. New estimators
  are deferred until then.
- **A6 acceptance.** Every published number links to the commit, command, environment
  and raw result. Methodology and status are published while no results exist.
- **A6 progress (2026-12-24).** The [first report](docs/reports/2026-12-synthetic-benchmark.md)
  covers 0.1.0 from PyPI with 100 seeds. A test checks its tables against the raw result.
  AutoPricing selected the mean in 29 of 100 `linear-randomized` runs, and those runs lost a
  median of 12.8% of contribution against 0.4% with the linear model. This supports A4.

### Track B · Computational performance and Rust

| Task | Priority | Depends on | Status |
| --- | --- | --- | --- |
| B1 Python performance baseline with pyperf and CI smoke runs | P1 | — | Done in [PR #7](https://github.com/sciprice/autopricing/pull/7) |
| B2 Profiling report and candidate kernel selection | P2 | B1 | Done in [PR #9](https://github.com/sciprice/autopricing/pull/9) |
| B3 Batch scenario evaluation API in pure Python | P2 | B2, API review | Done in [PR #10](https://github.com/sciprice/autopricing/pull/10) |
| B4 Time-boxed native kernel experiment on a branch | P3 | B2, B3, decision 0002 | Blocked |
| B5 Parity tests, Rust CI and cross-platform wheels | P3 | Positive B4 result | Blocked |

- **First local baseline (B1, 2026-12-13).** pyperf 2.11, 60 values per benchmark,
  CPython 3.14.6 on an Apple M4 Pro under macOS, uncommitted tree based on 0bb4659. The
  machine was not idle (load average about 5). Medians grew linearly with size. Observation
  validation took 27 µs for 112 rows and 30 ms for 100,000 rows. `fit_demand` took 28 µs
  and 17 ms for the same sizes. Projecting 21 and 100,000 candidate prices took 5.5 µs
  and 32 ms. Every operation cost about 170–320 ns per row or candidate. These
  timings show where per-object Python overhead sits. They do not establish a bottleneck
  for realistic single-product workloads.
- **Profiling result (B2, 2026-12-13).** See the
  [profiling report](docs/reports/2026-12-profiling.md). No operation justifies native
  code. Time goes into creating and traversing Python objects. With prepared arrays,
  NumPy projected 100,000 prices about 300 times faster than `scenarios`. Converting
  `Observation` rows cost about as much as the current computation, and a pure-Python
  list path was about 4 times faster. A columnar batch API (B3) comes before any Rust
  experiment, and B4 stays blocked until a non-vectorizable workload takes more than
  about one second.
- **Batch projection (B3, 2026-12-13).** SciPrice chose plain list and tuple inputs, with
  no NumPy, and approved the public names `ScenarioBatch` and `DemandStudy.scenario_batch`
  in API review. Unsupported containers raise `ValueError`, matching the package's
  convention for invalid arguments. `DemandStudy.scenario_batch` returns a `ScenarioBatch` of columns equal to
  `scenarios` bit for bit, with the same errors. A local pyperf run on an Apple M4 Pro
  with CPython 3.14.6 used 20 processes with 3 values each. The load average was 4 to 5.
  `scenarios` took 5.48 µs, 260 µs and 32.3 ms for 21, 1,000 and 100,000 prices. The batch
  took 3.22 µs, 111 µs and 10.9 ms, about 1.7, 2.3 and 3.0 times faster. A first version
  was about 20% faster still. It did not copy the input or check the type of `unit_cost`,
  and review showed those gaps could break parity. Deferred:
  columnar input to fitting, multi-product batches, and a separate signal when only the
  mean model was eligible.
- **B1 acceptance.** Local suite covers fitting and scenario projection across series
  lengths and candidate counts. Results report median, dispersion, hardware, Python
  build and repetitions. CI only checks that benchmarks run.
- **B2 acceptance.** Profiles of representative small and large workloads name the hot
  spot, or conclude that none justifies native code.
- **B3 acceptance.** A batch API evaluates many prices or products in one call, with a
  pure-Python reference that later native code must match. **Decision:** Public API change.
- **B4 acceptance.** End-to-end timings include conversion. The speedup threshold is set
  before measurement. Negative results are documented. **Decision:** Packaging option
  and any binary publication.

### Track C · Project presentation

| Task | Priority | Depends on | Status |
| --- | --- | --- | --- |
| C1 README redesign with an executable, CI-checked quickstart | P1 | — | Done in [PR #16](https://github.com/sciprice/autopricing/pull/16) |
| C2 Workflow diagram distinguishing implemented and planned stages | P2 | C1 | Proposed |
| C3 Extension guide for scenarios, baselines and estimators | P2 | A3 | Done in [PR #27](https://github.com/sciprice/autopricing/pull/27) |
| C4 Publish documentation and benchmark methodology | P1 | Pages approval | Done in [PR #8](https://github.com/sciprice/autopricing/pull/8) |

- **C1 acceptance.** Describes only current behavior. The quickstart runs in CI. Badges
  are limited to live checks. No unpublished installation commands or performance
  claims. **Decision:** Existing SciPrice visual identity, if any, before adding assets.
- **C1 progress (2026-12-22).** The README quickstart is a self-contained script. A test
  runs it on each supported Python version and compares its output with the README. The
  only badge is the live CI status. No visual assets were added, so the visual identity
  decision stays open.
- **C2 acceptance.** Accessible SVG that works in light and dark themes, with descriptive
  alternative text. Planned stages are labeled.
- **C3 acceptance.** Examples for a scenario and a baseline run in CI against the real
  harness. The guide states the rules the harness enforces, and sends estimator changes
  through a proposal first.

### Track D · Portfolio pricing research

Keep demand estimation and business rules separate. Evaluate Google OR-Tools
CP-SAT as an optional backend for decisions that link products. For independent
products, scanning each price grid already gives the best modeled contribution.
Keep the base installation dependency-free.

| Task | Priority | Depends on | Status |
| --- | --- | --- | --- |
| O1 Define objectives, price grids, eligibility, constraints and result statuses | P1 | Methodology proposal | Proposed |
| O2 Build a pure Python single-product reference | P1 | O1 | Proposed |
| O3 Verify against analytical optima, boundaries and synthetic demand truth | P1 | O2, A7 coordination | Proposed |
| O4 Prototype CP-SAT on fixed synthetic portfolios outside the package | P1 | Independent experiment | Benchmarked |
| O5 Compare with exhaustive search and qualify larger workloads | P1 | O4 | Scale measured, qualification open |
| O6 Decide on an optional, solver-independent portfolio API | P2 | O1–O5, API review | Blocked |
| O7 Study multi-period markdowns and shared inventory | P3 | O6 | Proposed |
| O8 Evaluate decisions under demand uncertainty | P3 | O3, O6 | Isolated stress test complete, integration open |

For O5, verify exact objectives and feasibility, including ties and contradictory
rules. Distinguish proven optima from time-limited solutions and unknown results.
Before O6, measure resource use and optimality gaps at 100, 1,000 and 10,000
products, check rounding and overflow, and review platform and dependency support.
A7 remains open for end-to-end evidence. A solver can optimize supplied projections
even when price response is unidentified. Require a policy for abstaining in that
case and measure decision loss under model error before recommending prices.

**O4–O5 evidence.** In the [isolated comparison](experiments/README.md), CP-SAT
matched exhaustive search on 19 optimal and 11 infeasible portfolios. Enumeration
was faster at three products and CP-SAT at six and nine. The [weekly catalog benchmark](experiments/scale.md)
covers 100, 1,000 and 10,000 products. One worker matched greedy at the largest
size within 30 seconds. Eight workers proved all three optima in under 12 seconds
each. Rounding, overflow and platform review remain open. The package stays dependency-free.

**O8 preliminary evidence.** The [paired stress test](experiments/uncertainty.md)
uses fixed synthetic decisions outside the package. With independent level and
slope noise, CP-SAT improved median contribution over greedy at all three sizes
but exceeded markdown budgets more often. Reassigning price sensitivities made
unchanged prices preferable in most draws. Test budget reserves and a rule for
keeping current prices when response estimates are unreliable. O3 and O6 remain
prerequisites for evaluating an integrated optimizer.

**O8 risk-aware comparison.** On [fresh synthetic catalogs](experiments/risk.md)
the conservative policy beat unchanged prices on average when sensitivities
were shuffled, but gave up contribution under independent noise. Its planning
stresses ruled out all price increases on these catalogs. It lost to unchanged
prices under flat response. No markdown budget overrun was observed and the
reserve never bound. Separate reserve-only tests and evidence for when to
abstain remain open. No adoption decision follows from this comparison.

**O8 adaptive comparison.** In the [historical confidence benchmark](experiments/adaptive.md),
adaptive decisions led on mixed synthetic catalogs at 1,000 and 10,000 items.
Standard CP-SAT led with accurate forecasts. Risk-aware pricing led after a
sudden change. With identical future demand at 10,000 products, the adaptive
gain over holding was 1.26% with historical warning and −2.67% without it.
Test gradual drift, detection delay and equal access to historical evidence
before deciding how to use these experimental policies.

**O8 drift monitoring.** In the [16-week benchmark](experiments/monitor.md),
adaptive pricing with risk-aware fallback improved the full-horizon result
after a sudden shift at 10,000 items from −1.21% to +1.01% versus holding.
The catalog-wide detector missed every quarter-catalog change at the two
larger sizes. Fallback also sacrificed contribution under flat response.
Test group-level monitoring, sparse observations and measurement costs before
considering integration. The experiment assumes a separate randomized panel.

**O8 hierarchical monitoring.** In the [sparse-panel comparison](experiments/hierarchy.md)
with explicit observation costs, the hierarchy improved on catalog monitoring
for clustered drift at 10,000 items (+2.10% versus +1.69% over holding).
Standard CP-SAT earned +2.42%. Targeting was poor for scattered changes.
At 100 products the global rule activated on 84.44% of stable paths. Test
minimum evidence gates and false alarm calibration under stockouts and
repeated monitoring before any adoption decision.

**O8 evidence-aware comparison.** The [isolated calibration study](experiments/evidence.md)
reduced 100-product stable-path alarms from 82.22% to 2.22%, but the combined
policy missed the 5% target in the volume surge (7.78%). Calibration alone
explained most of the stable improvement. The forecast-based stockout
correction increased response MAE versus capped sales on matched records in
all 27 size and scenario combinations. Retest on unseen catalogs, separating
alarm calibration from demand estimation. No package dependencies changed.

**Isolated demand estimation evidence.** The [scientific library comparison](experiments/estimators.md)
verified ordinary PPML against scikit-learn and statsmodels. With known severe
stockouts, a censored Poisson likelihood fitted with SciPy reduced synthetic
mean-demand MAE from 5.506 for the package to 1.250 units per day and
elasticity MAE from 1.221 to 0.300. Under overdispersion its nominal 95%
intervals covered only 36.5% of true elasticities. Test a censored negative
binomial model with estimated dispersion, uncertain inventory records and
new holdouts before an estimator proposal. Public behavior and core
dependencies remain unchanged.
