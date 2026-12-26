"""The dataset catalog must be complete and must not automate restricted data."""

import copy
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from benchmarks.datasets import CATALOG, load_catalog, render_table

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "benchmarks" / "schemas" / "dataset-catalog.schema.json"
PAGE = ROOT / "docs" / "datasets.md"
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))


def automated():
    """A catalog with one entry that may be downloaded automatically."""
    catalog = load_catalog()
    item = copy.deepcopy(catalog["datasets"][0])
    assert item["id"] == "uci-online-retail-ii"
    item["acquisition"]["mode"] = "automated"
    item["files"] = [
        {"name": "a", "url": "https://example.org/a", "sha256": "0" * 64, "hash_note": "Pinned."}
    ]
    return {"version": 1, "datasets": [item]}


def test_catalog_follows_its_schema():
    Draft202012Validator.check_schema(VALIDATOR.schema)
    VALIDATOR.validate(load_catalog())


def test_ids_are_unique_and_dates_are_real():
    datasets = load_catalog()["datasets"]
    assert len({item["id"] for item in datasets}) == len(datasets)
    for item in datasets:
        date.fromisoformat(item["terms"]["verified_on"])


def test_an_open_and_pinned_dataset_may_be_automated():
    VALIDATOR.validate(automated())


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("terms", "license", None),
        ("terms", "commercial_use", "not_allowed"),
        ("terms", "commercial_use", "unclear"),
        ("terms", "redistribution", "not_allowed"),
        ("terms", "redistribution", "unclear"),
        ("terms", "agreement_required", True),
        ("files", "sha256", None),
        ("files", "url", ...),
    ],
)
def test_restricted_or_unpinned_data_cannot_be_automated(section, field, value):
    catalog = automated()
    item = catalog["datasets"][0]
    target = item["files"][0] if section == "files" else item[section]
    if value is ...:
        del target[field]
    else:
        target[field] = value
    assert not VALIDATOR.is_valid(catalog)

    item["acquisition"]["mode"] = "user_supplied"
    VALIDATOR.validate(catalog)


@pytest.mark.parametrize(
    "field",
    ["terms", "version", "files", "schema", "preparation", "tasks", "limitations"]
    + ["identification", "source_url", "acquisition"],
)
def test_every_entry_needs_the_full_record(field):
    catalog = automated()
    del catalog["datasets"][0][field]
    assert not VALIDATOR.is_valid(catalog)


def test_repeated_keys_are_rejected(tmp_path):
    path = tmp_path / "catalog.yml"
    path.write_text("terms:\n  license: MIT\n  license: null\n", encoding="utf-8")
    with pytest.raises(yaml.constructor.ConstructorError, match="license"):
        load_catalog(path)


def test_catalog_cannot_construct_python_objects(tmp_path):
    path = tmp_path / "catalog.yml"
    path.write_text("a: !!python/object/apply:os.getcwd []\n", encoding="utf-8")
    with pytest.raises(yaml.constructor.ConstructorError):
        load_catalog(path)


def test_page_matches_the_catalog():
    _, _, rest = PAGE.read_text(encoding="utf-8").partition("<!-- catalog:start -->\n")
    table, end, _ = rest.partition("<!-- catalog:end -->")
    assert end
    assert table.strip() == render_table(load_catalog())


def test_no_dataset_is_stored_next_to_the_catalog():
    files = {path.name for path in CATALOG.parent.iterdir() if path.name != "__pycache__"}
    assert {name for name in files if not name.endswith(".py")} == {"catalog.yml"}
