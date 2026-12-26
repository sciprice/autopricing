"""Read UCI Online Retail II and turn its order lines into daily series.

The rules and their reasons are in docs/reports/2026-12-online-retail.md. Only the
standard library is used: an .xlsx workbook is a zip archive of XML files.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path
from statistics import median_low
from typing import NamedTuple
from xml.etree.ElementTree import iterparse

from autopricing import Observation
from benchmarks.datasets.acquire import entry, verify

DATASET_ID = "uci-online-retail-ii"
WORKBOOK = "online_retail_II.xlsx"
HEADER = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]
# Day zero of the workbook's date system, valid for dates from March 1900.
EPOCH = date(1899, 12, 30)
PRODUCT_CODE = re.compile(r"\d{5}[A-Z]*")
_NAMESPACE = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


class Line(NamedTuple):
    """One order line. A cancellation has an invoice that starts with C."""

    invoice: str
    code: str
    quantity: int
    day: date
    price: float
    customer: str


@dataclass(frozen=True, slots=True)
class ProductDay:
    """Sales of one product on one day."""

    day: date
    units: int
    median_price: float
    average_price: float


# --- Workbook -------------------------------------------------------------------


def read_archive(path: Path) -> list[list[Line]]:
    """Order lines of each sheet, after checking the archive against the catalog."""
    (file,) = entry(DATASET_ID)["files"]
    verify(path, file["sha256"])
    with zipfile.ZipFile(path) as archive:
        workbook = io.BytesIO(archive.read(WORKBOOK))
    return read_workbook(workbook)


def read_workbook(workbook) -> list[list[Line]]:
    with zipfile.ZipFile(workbook) as archive:
        with archive.open("xl/sharedStrings.xml") as handle:
            strings = [
                "".join(text.text or "" for text in item.iter(f"{_NAMESPACE}t"))
                for _, item in iterparse(handle)
                if item.tag == f"{_NAMESPACE}si"
            ]
        names = sorted(n for n in archive.namelist() if n.startswith("xl/worksheets/sheet"))
        sheets = []
        for name in names:
            with archive.open(name) as handle:
                sheets.append(list(_lines(_rows(handle, strings))))
    return sheets


def _rows(handle, strings: list[str]) -> Iterator[list[str]]:
    """Cells of each row as text, with an empty string for a missing cell."""
    events = iterparse(handle, events=("start", "end"))
    data = None
    for event, element in events:
        if event == "start":
            if element.tag == f"{_NAMESPACE}sheetData":
                data = element
            continue
        if element.tag != f"{_NAMESPACE}row":
            continue
        cells = [""] * len(HEADER)
        for cell in element:
            value = cell.find(f"{_NAMESPACE}v")
            if value is None:
                continue
            kind = cell.get("t", "n")
            if kind not in ("s", "n"):
                raise ValueError(f"unexpected cell type {kind} at {cell.get('r')}")
            column = ord(cell.get("r")[0]) - ord("A")
            cells[column] = strings[int(value.text)] if kind == "s" else value.text
        yield cells
        data.clear()


def _lines(rows: Iterator[list[str]]) -> Iterator[Line]:
    if (header := next(rows)) != HEADER:
        raise ValueError(f"unexpected columns {header}")
    for invoice, code, _, quantity, moment, price, customer, _ in rows:
        yield Line(
            invoice=invoice.strip().upper(),
            code=code.strip().upper(),
            quantity=int(quantity),
            day=EPOCH + timedelta(days=int(float(moment))),
            price=float(price),
            customer=customer.strip(),
        )


# --- Cleaning -------------------------------------------------------------------


def merge_sheets(sheets: list[list[Line]]) -> tuple[list[Line], int]:
    """All lines, counting invoices that both sheets contain once."""
    merged: list[Line] = []
    repeated = 0
    for sheet in sheets:
        seen = {line.invoice for line in merged}
        again = [line for line in sheet if line.invoice in seen]
        invoices = {line.invoice for line in again}
        if Counter(again) != Counter(line for line in merged if line.invoice in invoices):
            raise ValueError("an invoice differs between the sheets")
        repeated += len(again)
        merged += [line for line in sheet if line.invoice not in seen]
    return merged, repeated


def product_days(sheets: list[list[Line]]) -> tuple[dict[str, list[ProductDay]], dict[str, int]]:
    """Daily sales of each product in date order, and the number of lines at each step."""
    lines, repeated = merge_sheets(sheets)
    cancellations = [line for line in lines if line.invoice.startswith("C")]
    orders = [line for line in lines if not line.invoice.startswith("C")]
    positive = [line for line in orders if line.price > 0 and line.quantity > 0]
    sales = [line for line in positive if PRODUCT_CODE.fullmatch(line.code)]

    # A cancellation removes one line with the same day, customer, product and price and
    # the opposite quantity. A line without a customer number cannot be matched.
    pending = Counter(_key(line, -line.quantity) for line in cancellations if line.customer)
    kept = []
    for line in sales:
        key = _key(line, line.quantity)
        if line.customer and pending[key] > 0:
            pending[key] -= 1
        else:
            kept.append(line)

    grouped: dict[str, dict[date, list[Line]]] = defaultdict(lambda: defaultdict(list))
    for line in kept:
        grouped[line.code][line.day].append(line)
    days = {
        code: [_product_day(day, by_day[day]) for day in sorted(by_day)]
        for code, by_day in sorted(grouped.items())
    }
    counts = {
        "rows": sum(map(len, sheets)),
        "repeated_rows": repeated,
        "cancellation_rows": len(cancellations),
        "nonpositive_rows": len(orders) - len(positive),
        "other_code_rows": len(positive) - len(sales),
        "sale_rows": len(sales),
        "cancelled_same_day_rows": len(sales) - len(kept),
        "used_rows": len(kept),
        "products": len(days),
        "product_days": sum(map(len, days.values())),
    }
    return days, counts


def _key(line: Line, quantity: int) -> tuple:
    return line.day, line.customer, line.code, line.price, quantity


def _product_day(day: date, lines: list[Line]) -> ProductDay:
    units = sum(line.quantity for line in lines)
    # Exact arithmetic keeps the average within the prices paid, whatever the line order.
    paid = sum(Fraction(line.price) * line.quantity for line in lines)
    return ProductDay(day, units, median_low(line.price for line in lines), float(paid / units))


def blocks(days: Iterable[ProductDay], size: int) -> list[tuple[ProductDay, ...]]:
    """Consecutive full blocks from the first day. The remainder is dropped."""
    days = tuple(days)
    return [days[i : i + size] for i in range(0, len(days) - size + 1, size)]


def observations(block: Iterable[ProductDay], price: str) -> tuple[Observation, ...]:
    """Rows for AutoPricing, with ``median_price`` or ``average_price`` as the price."""
    return tuple(Observation(day.day, getattr(day, price), day.units) for day in block)
