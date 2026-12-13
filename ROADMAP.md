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

### P1 · Measure coverage and close meaningful gaps

- **Objective and gap.** The existing tests lack a measured coverage baseline.
- **Scope and dependencies.** Add pytest-cov to the uv dev group, lock it, measure
  package line and branch coverage and publish a terminal report in one CI job.
- **Acceptance.** Record the baseline before enforcing a floor. Target at least 80%
  initially and progress toward 90% with meaningful tests.
- **Tests.** Confirm unimported modules count, inspect missed paths and compare
  clean local and CI runs with the same interpreter.
- **Decision.** Maintainer selects the metric and threshold after baseline review.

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
