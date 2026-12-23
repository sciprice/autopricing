"""Fail unless a tag, the package metadata, citation and changelog name one release."""

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(tag: str) -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    version = project["version"]
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    heading = rf"^## {re.escape(version)} · \d{{4}}-\d{{2}}-\d{{2}}$"
    problems = [
        message
        for failed, message in (
            (tag != f"v{version}", f"tag {tag} does not match version {version}"),
            (not re.fullmatch(r"\d+\.\d+\.\d+", version), f"{version} is not a final version"),
            (f'version: "{version}"' not in citation.splitlines(), "CITATION.cff differs"),
            (not re.search(heading, changelog, re.MULTILINE), "CHANGELOG.md has no dated entry"),
            ("not on PyPI yet" in readme, "README.md says the package is not on PyPI"),
            ("not been released yet" in security, "SECURITY.md says there is no release"),
        )
        if failed
    ]
    if problems:
        sys.exit("\n".join(problems))
    print(f"{tag} is consistent")


if __name__ == "__main__":
    main(sys.argv[1])
