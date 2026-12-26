"""Published reports must match their raw results exactly."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from benchmarks import drift, online_retail, recent, report, rolling
from benchmarks.run import SUITE

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "benchmarks" / "schemas" / "result.schema.json"
RENDERERS = {
    SUITE: report.render,
    rolling.SUITE: rolling.render,
    drift.SUITE: rolling.render,
    recent.SUITE: recent.render,
    online_retail.SUITE: online_retail.render,
}
RAW_RESULTS = sorted((ROOT / "docs" / "reports").glob("*.json"))


def test_a_report_is_published():
    assert RAW_RESULTS


@pytest.mark.parametrize("raw", RAW_RESULTS, ids=lambda path: path.stem)
def test_report_matches_its_raw_result(raw):
    result = json.loads(raw.read_text(encoding="utf-8"))
    if result["suite"] == SUITE:
        Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8"))).validate(result)
    assert result["environment"]["git_dirty"] is False
    assert len(result["environment"]["git_commit"]) == 40

    page = raw.with_suffix(".md").read_text(encoding="utf-8")
    _, _, rest = page.partition("<!-- results:start -->\n")
    generated, end, _ = rest.partition("<!-- results:end -->")
    assert end
    assert generated.strip() == RENDERERS[result["suite"]](result).strip()
    assert f"]({raw.name})" in page
