# AutoPricing governance

AutoPricing is the flagship project of **SciPrice** · *The Science of Pricing*.

## Stewardship

SciPrice stewards the repository and designates maintainers through repository access.
Maintainers triage issues, review changes, and explain material decisions in the
relevant issue or pull request. SciPrice owns decisions about licensing, releases, and
changes to governance. No commercial endorsement follows from a contribution.

## Decision process

- Small changes use pull request review with reproducible checks.
- Public API, methodology, and governance changes start with a proposal that records
  the problem, tradeoffs, evidence, and migration implications.
- Changes to modeling behavior require a comparison against the relevant baseline and
  a review of data leakage, assumptions, and application limits.
- Maintainers disclose conflicts of interest and recuse themselves when appropriate.
- SciPrice records final decisions and their rationale in the relevant issue or pull
  request.

Anyone may raise questions or propose improvements through
[GitHub Issues](https://github.com/sciprice/autopricing/issues). The
[community standards](CODE_OF_CONDUCT.md) apply to project spaces.

## Review while SciPrice has one maintainer

Every change goes through a pull request. The founding maintainer,
[@MuzafferEstelik](https://github.com/MuzafferEstelik), owns review across the
repository. The [ownership file](.github/CODEOWNERS) routes review requests.
SciPrice revisits the self-review exception when another maintainer joins.

1. Wait for the checks below to pass on the current revision. Resolve outstanding
   findings and review the full diff, including generated lockfile changes.
2. For a founder-authored change, the founder may record a self-review in the PR
   description or a comment. Include the head SHA, reviewer, results, risks and
   decision. Never use another account to simulate independent approval.
3. For an external or automated PR, including Dependabot, require an approving
   GitHub review from a maintainer other than the author. Keep external code intake
   subject to the [contribution terms](CONTRIBUTING.md).
4. Repeat checks and review after each new commit. Only a maintainer may merge
   once the applicable review is recorded. A passing run alone grants no merge authority.

### Checks for main

The main branch ruleset requires these exact AutoPricing CI job names. Changing them
needs founder authorization. Renaming a job blocks every merge until the ruleset is
updated to match. Review CodeQL results alongside them. See the
[hardening roadmap](ROADMAP.md) for setup and enforcement limits.

- `Python 3.11`
- `Python 3.12`
- `Python 3.13`
- `Python 3.14`
- `Python 3.15`
- `Windows, Python 3.11`
- `Windows, Python 3.15`
- `Lint, docs, and distributions`
