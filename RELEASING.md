# Releasing AutoPricing

Only SciPrice releases AutoPricing. Publishing needs three separate founder actions:
merging the release pull request, pushing the tag, and approving the deployment. PyPI never
lets a version be uploaded twice, so a mistake costs a version number.

## Set up once

Follow this order, so that publishing is protected before PyPI accepts it.

1. **GitHub environment:** in Settings → Environments, create `pypi`. Add the founder as a
   required reviewer and allow deployments only from tags matching `v*`. Then add the
   environment variable `PYPI_ENVIRONMENT_CONFIGURED` with the value `true`. The workflow
   refuses to publish without it.
2. **GitHub tags:** in Settings → Rules → Rulesets, add a tag ruleset for `v*` that
   restricts creation, updates and deletion to the founder.
3. **PyPI:** under Your account → Publishing, add a pending trusted publisher with project
   `autopricing`, owner `sciprice`, repository `autopricing`, workflow `release.yml` and
   environment `pypi`. No API token is needed. A pending publisher does not reserve the name.

## Release a version

1. Open a release pull request that:
   - sets the version in `pyproject.toml` and `CITATION.cff`, then runs `uv lock`;
   - renames `Unreleased` in `CHANGELOG.md` to `X.Y.Z · YYYY-MM-DD`;
   - for the first release, replaces the "not on PyPI yet" text in `README.md` with
     `pip install autopricing`, and updates the status in the classifiers and `SECURITY.md`.
2. Check the metadata with `python .github/scripts/check_release.py vX.Y.Z`.
3. Merge after review. For the first release, finish the setup above before merging: the
   README and the documentation site then tell people to install a name that anyone could
   still register, so publish promptly. In Actions, run **Release AutoPricing** manually
   on main. A manual run builds and tests the distributions and never publishes.
4. Tag the merged commit and push the tag.
5. Inspect the `distributions` artifact, then approve the `pypi` deployment.
6. Install the published version in a clean environment, run the README quickstart, and
   create the GitHub release from the changelog entry.
7. Open a pull request that sets the next `.dev0` version.

## If a release is wrong

Yank the version on PyPI, which keeps it available to users who pinned it. Fix the problem
in a new patch version. Do not move or reuse a tag. For a vulnerability, follow
[SECURITY.md](SECURITY.md) and publish an advisory.
