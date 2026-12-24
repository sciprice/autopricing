# 0003 · Dependency license and vulnerability policy

- **Status:** Proposed. Merging this record approves it
- **Date:** 2026-12-24
- **Scope:** Python packages in `uv.lock` and GitHub Actions in workflows

## Context

The published `autopricing` package has no runtime dependencies and vendors no third-party
code. Everything below is a tool used to develop, test, document or release it. No tool's
code is distributed with the package.

## Inventory on 2026-12-24

`uv.lock` holds 72 third-party packages (73 versions, because NumPy has two). License
metadata came from PyPI and was compared with GitHub's dependency graph.

| Group | Packages |
| --- | --- |
| Permissive: MIT, MIT-0, BSD, Apache-2.0, PSF-2.0 | 67 |
| Permissive, several licenses combined: NumPy | 1 |
| Weak copyleft, MPL-2.0: certifi, hypothesis, pathspec | 3 |
| Mixed, with some GPL: docutils | 1 |
| Unknown | 0 |

- docutils is public domain and BSD, apart from one GPL Emacs file in its source archive.
  Only Twine needs it, through readme-renderer.
- Nine of the ten GitHub Actions, and actionlint, use the MIT license. The PyPI publishing
  action uses BSD-3-Clause. uv is offered under Apache-2.0 or MIT.
- GitHub's graph has no license for backports-tarfile or for any Action. PyPI and the
  action repositories do.
- The graph also labels development tools as runtime dependencies, so the review job
  checks every scope.

GitHub's side of the inventory can be reproduced with:

```sh
gh api repos/sciprice/autopricing/dependency-graph/sbom
```

## Decision

The `Dependency review` job applies these rules to dependencies that a pull request adds
or changes.

1. **Vulnerabilities:** fail on a known vulnerability of moderate severity or higher.
2. **Licenses:** fail unless the license is on the list in
   [dependency-review.yml](https://github.com/sciprice/autopricing/blob/main/.github/workflows/dependency-review.yml).
   The list contains the licenses in the inventory, apart from the GPL.
3. **Unknown licenses:** the job reports them without failing. The reviewer finds the
   license and records it in the pull request before merging.
4. **Exceptions:** docutils is the only one. Review it by 2027-12-31, or earlier if
   something other than Twine starts to need it. A new exception names the package, the
   reason and a review date in this record.
5. **Runtime dependencies:** the license list is not enough. A runtime dependency also
   needs its own justification and maintainer approval, because users would install it.

## Consequences

- A tool under a license that is not listed needs a decision before it can be added.
- License metadata can be wrong. This policy is an engineering control, not legal advice.
