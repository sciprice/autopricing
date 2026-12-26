"""Reading, cleaning and scoring of real sales, tested on made-up orders."""

import copy
import io
import json
import random
import zipfile
from datetime import date, timedelta
from math import sqrt
from pathlib import Path

import pytest

from autopricing import Observation, fit_demand
from benchmarks import online_retail as study
from benchmarks.datasets import acquire
from benchmarks.datasets import online_retail as retail
from benchmarks.datasets.online_retail import Line, ProductDay

DAY = date(2010, 3, 1)


def line(invoice="1", code="10001", quantity=2, day=DAY, price=1.5, customer="7"):
    return Line(invoice, code, quantity, day, price, customer)


# --- Workbook -------------------------------------------------------------------


def workbook(*sheets, header=retail.HEADER, kind=None):
    """A minimal .xlsx with text in the shared strings, as in the real file."""
    strings, parts = [], []
    for sheet in sheets:
        rows = []
        for r, row in enumerate([header, *sheet], start=1):
            cells = []
            for c, value in enumerate(row):
                ref = f"{'ABCDEFGH'[c]}{r}"
                if value is None:
                    continue
                if isinstance(value, str):
                    strings.append(value)
                    cells.append(f'<c r="{ref}" t="{kind or "s"}"><v>{len(strings) - 1}</v></c>')
                else:
                    cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            rows.append(f'<row r="{r}">{"".join(cells)}</row>')
        parts.append("".join(rows))
    space = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        items = "".join(f"<si><t>{text}</t></si>" for text in strings)
        archive.writestr("xl/sharedStrings.xml", f"<sst {space}>{items}</sst>")
        for number, part in enumerate(parts, start=1):
            archive.writestr(
                f"xl/worksheets/sheet{number}.xml",
                f"<worksheet {space}><sheetData>{part}</sheetData></worksheet>",
            )
    buffer.seek(0)
    return buffer


def test_workbook_cells_become_order_lines():
    # 40148.75 is 18:00 on 2009-12-01. Codes and invoices can be numbers or text.
    first = [489434, "85123a ", "LIGHT", 12, 40148.75, 6.95, 13085, "United Kingdom"]
    second = ["c489449", 22087, None, -3, 40149, 2.1, None, "Australia"]
    assert retail.read_workbook(workbook([first], [second])) == [
        [Line("489434", "85123A", 12, date(2009, 12, 1), 6.95, "13085")],
        [Line("C489449", "22087", -3, date(2009, 12, 2), 2.1, "")],
    ]


def test_unexpected_columns_and_cell_types_are_rejected():
    with pytest.raises(ValueError, match="unexpected columns"):
        retail.read_workbook(workbook([], header=["InvoiceNo", *retail.HEADER[1:]]))
    with pytest.raises(ValueError, match="unexpected cell type"):
        retail.read_workbook(workbook([], kind="e"))


def test_an_archive_with_another_hash_is_not_opened(tmp_path):
    path = tmp_path / "online_retail_ii.zip"
    path.write_bytes(b"not the pinned file")
    with pytest.raises(acquire.AcquisitionError, match="SHA-256"):
        retail.read_archive(path)


# --- Cleaning -------------------------------------------------------------------


def test_repeated_invoices_count_once_even_with_identical_lines():
    shared = [line("5"), line("5")]
    merged, repeated = retail.merge_sheets([[line("4"), *shared], [*shared, line("6")]])
    assert [item.invoice for item in merged] == ["4", "5", "5", "6"]
    assert repeated == 2


def test_an_invoice_that_differs_between_sheets_is_an_error():
    with pytest.raises(ValueError, match="differs"):
        retail.merge_sheets([[line("5")], [line("5", quantity=3)]])


def test_rows_that_are_not_sales_of_products_are_removed_and_counted():
    lines = [
        line("1"),
        line("2", price=0.0),
        line("3", quantity=-4),
        line("4", code="POST"),
        line("A5", code="B", price=-11.0),
        line("6", code="10001AB"),
    ]
    days, counts = retail.product_days([lines])
    assert set(days) == {"10001", "10001AB"}
    assert counts["nonpositive_rows"] == 3
    assert counts["other_code_rows"] == 1
    assert counts["used_rows"] == counts["product_days"] == 2


def test_each_same_day_cancellation_removes_one_matching_line():
    lines = [line("1"), line("2"), line("C3", quantity=-2)]
    days, counts = retail.product_days([lines])
    assert days["10001"][0].units == 2
    assert counts["cancelled_same_day_rows"] == 1


@pytest.mark.parametrize(
    "change",
    [
        {"day": DAY + timedelta(days=1)},
        {"customer": "8"},
        {"code": "10002"},
        {"price": 1.6},
        {"quantity": -1},
    ],
)
def test_other_cancellations_do_not_change_sales(change):
    cancellation = line("C2", quantity=-2)._replace(**change)
    days, counts = retail.product_days([[line("1"), cancellation]])
    assert days["10001"] == [ProductDay(DAY, 2, 1.5, 1.5)]
    assert counts["cancelled_same_day_rows"] == 0
    assert counts["cancellation_rows"] == 1


def test_cancellations_without_a_customer_are_not_matched():
    lines = [line("1", customer=""), line("C2", quantity=-2, customer="")]
    assert retail.product_days([lines])[0]["10001"][0].units == 2


def test_the_price_of_a_day_is_the_lower_median_over_lines():
    lines = [
        line("1", quantity=1, price=4.0),
        line("2", quantity=1, price=3.0),
        line("3", quantity=98, price=1.0),
        line("4", quantity=1, price=5.0),
    ]
    (day,) = retail.product_days([lines])[0]["10001"]
    assert (day.units, day.median_price) == (101, 3.0)
    assert day.average_price == pytest.approx((4 + 3 + 98 + 5) / 101)


def test_blocks_are_consecutive_and_drop_the_remainder():
    days = [ProductDay(DAY + timedelta(days=i), 1, 1.0, 1.0) for i in range(7)]
    assert retail.blocks(days, 3) == [tuple(days[:3]), tuple(days[3:6])]
    assert retail.blocks(days[:2], 3) == []


# --- Scoring --------------------------------------------------------------------


def series(seed=0, slope=-8.0, days=study.SERIES_DAYS):
    draw = random.Random(seed)
    rows = []
    for i in range(days):
        price = draw.choice([2.0, 2.5, 3.0, 3.5])
        units = max(1, round(60 + slope * price + draw.uniform(-3, 3)))
        rows.append(Observation(DAY + timedelta(days=i), price, units))
    return tuple(rows)


def test_errors_match_a_direct_calculation():
    rows = series()
    record = study.evaluate_series(rows)
    history, test = rows[:98], rows[98:]
    average = sum(r.units for r in history) / 98
    expected = sum(abs(average - r.units) for r in test) / 14 / average
    assert record["scaled_error"]["mean"] == pytest.approx(expected, rel=1e-12)
    assert record["test_days_scored"] == 14
    for name, days in study.VALIDATION_DAYS.items():
        user = fit_demand(rows, validation_size=days, test_size=14)
        assert record["selected"][name] == user.model_name == "linear"
        assert record["scaled_error"][name] == pytest.approx(user.test_mae / average, rel=1e-12)


def test_test_days_affect_neither_the_models_nor_the_scale():
    rows = series()
    changed = (*rows[:98], *(Observation(r.period, r.price, r.units * 9) for r in rows[98:]))
    before, after = study.evaluate_series(rows), study.evaluate_series(changed)
    for key in ("selected", "average_units", "history_prices", "test_days_scored"):
        assert before[key] == after[key]
    assert before["scaled_error"] != after["scaled_error"]


def test_all_methods_are_scored_only_on_days_inside_the_history_prices():
    rows = list(series())
    rows[-1] = Observation(rows[-1].period, 99.0, 10_000)
    record = study.evaluate_series(tuple(rows))
    assert record["test_days_scored"] == 13
    assert max(record["scaled_error"].values()) < 1


def test_series_without_a_scored_day_or_a_price_change_are_reported():
    outside = [Observation(r.period, 99.0, r.units) for r in series()[98:]]
    record = study.evaluate_series((*series()[:98], *outside))
    assert record["test_days_scored"] == 0
    assert set(record["scaled_error"].values()) == {None}

    flat = tuple(Observation(r.period, 2.0, r.units) for r in series())
    record = study.evaluate_series(flat)
    assert record["history_prices"] == 1
    assert record["scaled_error"]["log-log-ols"] is record["scaled_error"]["ppml"] is None
    assert record["scaled_error"]["autopricing-56"] == record["scaled_error"]["mean"]


def test_interval_matches_a_hand_calculation():
    # Mean 2. Product totals of deviations are -2, 0 and 2, so the variance is 8 x 3/2.
    values = [("a", 1.0), ("a", 1.0), ("b", 2.0), ("c", 4.0)]
    center, low, high = study.clustered_interval(values)
    assert center == 2.0
    assert high - center == pytest.approx(1.96 * sqrt(12) / 4)
    assert center - low == pytest.approx(high - center)
    with pytest.raises(ValueError, match="two products"):
        study.clustered_interval([("a", 1.0), ("a", 2.0)])


def test_verdicts_and_quarters():
    assert study.verdict((-2, -3, -1)) == "helps"
    assert study.verdict((2, 1, 3)) == "hurts"
    assert study.verdict((0, -1, 1)) == "no clear difference"
    assert [study.quarter(d) for d in ("2010-03-31", "2010-04-01", "2011-12-01")] == [
        "2010 Q1",
        "2010 Q2",
        "2011 Q4",
    ]


def test_daily_table_hash_changes_with_any_value():
    days = {"10001": [ProductDay(DAY, 2, 1.5, 1.5)]}
    other = {"10001": [ProductDay(DAY, 2, 1.5, 1.4)]}
    assert study.fingerprint(days) != study.fingerprint(other)


# --- Download -------------------------------------------------------------------


class _Response(io.BytesIO):
    pass


def _item(content=b"data", **changes):
    item = copy.deepcopy(acquire.entry(retail.DATASET_ID))
    digest = acquire.hashlib.sha256(content).hexdigest()
    item["files"] = [{"name": "a.zip", "url": "https://example.org/a.zip", "sha256": digest}]
    item["files"][0].update(changes)
    return item


def _serve(content):
    return lambda request, timeout: _Response(content)


def test_a_download_is_kept_only_with_the_pinned_hash(tmp_path):
    with pytest.raises(acquire.AcquisitionError, match="SHA-256"):
        acquire.download(_item(), tmp_path, _serve(b"tampered"))
    assert list(tmp_path.iterdir()) == []
    (path,) = acquire.download(_item(), tmp_path, _serve(b"data"))
    assert path.read_bytes() == b"data"
    assert list(tmp_path.iterdir()) == [path]


def test_an_existing_file_is_checked_and_not_replaced(tmp_path):
    def refuse(request, timeout):
        raise AssertionError("must not download again")

    (tmp_path / "a.zip").write_bytes(b"data")
    acquire.download(_item(), tmp_path, refuse)
    (tmp_path / "a.zip").write_bytes(b"other")
    with pytest.raises(acquire.AcquisitionError, match="SHA-256"):
        acquire.download(_item(), tmp_path, refuse)
    assert (tmp_path / "a.zip").read_bytes() == b"other"


def test_unsafe_downloads_are_refused(tmp_path, monkeypatch):
    for changes in ({"url": "http://example.org/a.zip"}, {"name": "../a.zip"}):
        with pytest.raises(acquire.AcquisitionError):
            acquire.download(_item(**changes), tmp_path / "data", _serve(b"data"))
    monkeypatch.setattr(acquire, "MAX_BYTES", 3)
    with pytest.raises(acquire.AcquisitionError, match="larger"):
        acquire.download(_item(), tmp_path / "data", _serve(b"data"))
    assert not (tmp_path / "a.zip").exists()
    assert list((tmp_path / "data").iterdir()) == []


def test_restricted_datasets_are_never_downloaded(tmp_path):
    for item in acquire.load_catalog()["datasets"]:
        if item["id"] != retail.DATASET_ID:
            assert item["acquisition"]["mode"] == "user_supplied"
            with pytest.raises(acquire.AcquisitionError, match="supplied by you"):
                acquire.download(item, tmp_path, _serve(b"data"))
    with pytest.raises(acquire.AcquisitionError, match="not in the catalog"):
        acquire.entry("unknown")


# --- Published result -------------------------------------------------------------


def test_the_published_result_uses_the_pinned_archive_and_the_catalog_counts():
    root = Path(__file__).resolve().parents[2]
    raw = root / "docs" / "reports" / "2026-12-online-retail.json"
    dataset = json.loads(raw.read_text(encoding="utf-8"))["dataset"]
    item = acquire.entry(retail.DATASET_ID)
    assert dataset["archive_sha256"] == item["files"][0]["sha256"]
    assert dataset["attribution"] == item["terms"]["attribution"]
    record = " ".join([item["schema"]["notes"], *item["preparation"]])
    for step in ("rows", "repeated_rows", "cancellation_rows", "nonpositive_rows"):
        assert f"{dataset['counts'][step]:,}" in record
