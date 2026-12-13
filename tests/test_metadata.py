import hashlib
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# SHA-256 of https://www.apache.org/licenses/LICENSE-2.0.txt
APACHE_2_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"


def citation() -> dict[str, str]:
    fields = {}
    for line in (ROOT / "CITATION.cff").read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition(":")
        if separator and not line.startswith(" "):
            fields[key] = value.strip().strip('"')
    return fields


def test_license_file_is_the_official_apache_2_text():
    assert hashlib.sha256((ROOT / "LICENSE").read_bytes()).hexdigest() == APACHE_2_SHA256


def test_package_and_citation_metadata_agree():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    cited = citation()

    assert project["license"] == cited["license"] == "Apache-2.0"
    assert project["license-files"] == ["LICENSE"]
    assert cited["version"] == project["version"]
    assert cited["cff-version"] == "1.2.0"
