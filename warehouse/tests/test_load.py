from datetime import date

import fakesnow
import openpyxl
import pytest
import snowflake.connector
from warehouse.load import CENTERS, Rejected, load, read_all, read_workbook

NAMES = ["Alta California", *[f"Center {number:02d}" for number in range(CENTERS - 2)], "Westside"]


def workbook(path, label="November 2026", active=100, total=None, state_operated=None):
    """A workbook whose visible sheet shows a stale month, like many of the published files."""
    book = openpyxl.Workbook()
    page = book.active
    page.append(["Through March 2018"])
    for name in NAMES:
        page.append([name, 1, 1])
    data, notes = book.create_sheet("data"), book.create_sheet("header and footers")
    data.append(["data ranges loaded from SAS"])
    data.append([])
    data.append([None, "Stat0", "ES1", "Stat2", "TotCon", "Stat8", "StatU"])
    data.append([])
    for _ in NAMES:
        data.append([None, 20, 30, active, total or 150 + active + 15 - 100, state_operated, 15])
    notes.append(["Header"])
    notes.append([label])
    book.save(path)
    return path


def test_the_month_and_counts_come_from_the_data_sheet(tmp_path):
    month, rows, _ = read_workbook(workbook(tmp_path / "a.xlsx"))
    assert month == date(2026, 11, 1)
    assert rows[2][2:] == ("Alta California", "2", 100, False)


def test_duplicate_months_and_bad_counts_are_rejected(tmp_path):
    workbook(tmp_path / "a.xlsx")
    workbook(tmp_path / "b.xlsx")
    workbook(tmp_path / "c.xlsx", label="October 2026", active=-4)
    months, rejected = read_all(tmp_path)
    assert list(months) == [date(2026, 11, 1)]
    assert [entry["file"] for entry in rejected] == ["b.xlsx", "c.xlsx"]


def test_a_missing_label_is_rejected(tmp_path):
    with pytest.raises(Rejected):
        read_workbook(workbook(tmp_path / "a.xlsx", label="draft"))


@pytest.mark.parametrize(("total", "mismatches"), [(None, 0), (999, CENTERS)])
def test_the_star_schema_reconciles_to_published_totals(tmp_path, total, mismatches):
    workbook(tmp_path / "a.xlsx", total=total)
    months, _ = read_all(tmp_path)
    with fakesnow.patch(), snowflake.connector.connect(database="test", schema="test") as connection:
        summary, rows = load(connection, months)
    assert summary["exact_mismatches"] == mismatches
    hidden = [row for row in rows if row["status"] == "State operated"]
    assert all((row["low"], row["high"], row["suppressed"]) == (1, 10, True) for row in hidden)
