"""Download a dataset that the catalog allows, or check a copy that you supply.

Run from the repository root::

    uv run --locked python -m benchmarks.datasets.acquire uci-online-retail-ii

Nothing is read from a file until its SHA-256 equals the hash in the catalog.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from benchmarks.datasets import load_catalog

DATA_DIRECTORY = Path(__file__).resolve().parents[2] / "benchmark-data"
MAX_BYTES = 200_000_000
TIMEOUT_SECONDS = 60


class AcquisitionError(RuntimeError):
    """The dataset may not be downloaded, or the file is not the pinned one."""


def entry(dataset_id: str) -> dict:
    for item in load_catalog()["datasets"]:
        if item["id"] == dataset_id:
            return item
    raise AcquisitionError(f"{dataset_id} is not in the catalog")


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify(path: Path, expected: str) -> Path:
    """Return the path if the file has the expected hash, and raise otherwise."""
    actual = sha256(path)
    if actual != expected:
        raise AcquisitionError(f"{path} has SHA-256 {actual}, but the catalog has {expected}")
    return path


def download(item: dict, directory: Path = DATA_DIRECTORY, opener=urlopen) -> list[Path]:
    """Download every file of an entry, keeping only files that match their hash."""
    if item["acquisition"]["mode"] != "automated":
        raise AcquisitionError(
            f"{item['id']} must be supplied by you. {item['acquisition']['instructions']}"
        )
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for file in item["files"]:
        target = directory / file["name"]
        if target.parent != directory:
            raise AcquisitionError(f"{file['name']} is not a plain file name")
        if not target.exists():
            _fetch(file["url"], file["sha256"], target, opener)
        paths.append(verify(target, file["sha256"]))
    return paths


def _fetch(url: str, expected: str, target: Path, opener) -> None:
    """Write to a temporary file and rename it only after the hash matches."""
    if not url.startswith("https://"):
        raise AcquisitionError(f"{url} does not use HTTPS")
    request = Request(url, headers={"User-Agent": "autopricing-benchmarks"})
    descriptor, name = tempfile.mkstemp(dir=target.parent, suffix=".part")
    partial = Path(name)
    try:
        with (
            os.fdopen(descriptor, "wb") as output,
            opener(request, timeout=TIMEOUT_SECONDS) as response,
        ):
            size = 0
            while chunk := response.read(1 << 20):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise AcquisitionError(f"{url} is larger than {MAX_BYTES} bytes")
                output.write(chunk)
        verify(partial, expected)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dataset", help="id in benchmarks/datasets/catalog.yml")
    args = parser.parse_args(argv)
    try:
        item = entry(args.dataset)
        paths = download(item)
    except (AcquisitionError, OSError) as error:
        parser.exit(1, f"{error}\n")
    for path in paths:
        print(path)
    print(f"{item['terms']['license']}. Credit: {item['terms']['attribution']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
