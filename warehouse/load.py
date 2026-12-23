"""Load the monthly caseload workbooks into a Snowflake star schema.

The connection comes from snowflake.connector. Run as a script, it is patched by fakesnow, a local emulator.
"""

import json
import re
from datetime import datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent
STATUSES = {"Stat0": "0", "ES1": "1", "Stat2": "2", "Stat8": "8", "StatU": "U"}
NAMES = {"San Gab Pomona": "San Gabriel Pomona"}
CENTERS = 21


class Rejected(ValueError):
    pass


def month_label(book):
    for row in book["header and footers"].iter_rows(values_only=True):
        for value in row:
            match = re.search(r"([A-Z][a-z]+ 20\d\d)", str(value or ""))
            if match and "Report run" not in str(value):
                return datetime.strptime(match[1], "%B %Y").date()
    raise Rejected("no month label")


def center_names(book):
    names = [str(row[0]).strip() for row in book.worksheets[0].iter_rows(min_col=1, max_col=1, values_only=True) if row[0]]
    start = names.index("Alta California")
    names = [NAMES.get(name, name) for name in names[start:start + CENTERS]]
    if len(names) != CENTERS or names[-1] != "Westside":
        raise Rejected("unexpected regional center list")
    return names


def read_workbook(path):
    """The visible sheet can hold stale cached formulas, so read the data sheet that feeds it."""
    book = openpyxl.load_workbook(path, data_only=True)
    month, names, sheet = month_label(book), center_names(book), book["data"]
    header = next((row for row in sheet.iter_rows(max_row=10) if any(cell.value == "Stat0" for cell in row)), None)
    if header is None:
        raise Rejected("no status header")
    columns = {str(cell.value).strip(): cell.column for cell in header if cell.value}
    first = header[0].row + 2
    rows, totals = [], []
    for offset, center in enumerate(names):
        for label, code in STATUSES.items():
            if label not in columns:
                continue
            value = sheet.cell(first + offset, columns[label]).value
            if value is not None and (not isinstance(value, int | float) or value < 0 or value != int(value)):
                raise Rejected(f"bad count {value!r} for {center}")
            rows.append((path.name, month, center, code, None if value is None else int(value), value is None))
        total = sheet.cell(first + offset, columns["TotCon"]).value
        if not isinstance(total, int | float):
            raise Rejected(f"no published total for {center}")
        totals.append((month, center, int(total)))
    return month, rows, totals


def read_all(folder):
    months, rejected = {}, []
    for path in sorted(Path(folder).glob("*.xlsx")):
        try:
            month, rows, totals = read_workbook(path)
            if month in months:
                raise Rejected(f"duplicate month {month:%Y-%m}, already read from {months[month][0][0][0]}")
            months[month] = rows, totals
        except (Rejected, KeyError, ValueError) as error:
            rejected.append({"file": path.name, "reason": str(error)})
    return months, rejected


def statements(name):
    return [part.strip() for part in (ROOT / "sql" / name).read_text().split(";") if part.strip()]


def insert(cursor, table, rows, size=2000):
    marks = "(" + ", ".join(["%s"] * len(rows[0])) + ")"
    for start in range(0, len(rows), size):
        batch = rows[start:start + size]
        cursor.execute(f"INSERT INTO {table} VALUES " + ", ".join([marks] * len(batch)), [v for row in batch for v in row])


def load(connection, months):
    cursor = connection.cursor()
    for statement in statements("schema.sql"):
        cursor.execute(statement)
    insert(cursor, "stg_caseload", [row for rows, _ in months.values() for row in rows])
    insert(cursor, "stg_total", [row for _, totals in months.values() for row in totals])
    for statement in statements("transform.sql"):
        cursor.execute(statement)
    cursor.execute(statements("reconcile.sql")[0])
    keys = ["totals_checked", "exact_checks", "exact_mismatches", "range_mismatches"]
    summary = dict(zip(keys, map(int, cursor.fetchone()), strict=True))
    cursor.execute("SELECT COUNT(*), SUM(IFF(is_suppressed, 1, 0)) FROM fact_caseload")
    summary["fact_rows"], summary["suppressed_rows"] = map(int, cursor.fetchone())
    cursor.execute("SELECT month_start, regional_center, status_name, count_low, count_high, is_suppressed "
                   "FROM v_caseload ORDER BY month_start, regional_center, status_code")
    return summary, [{"month": f"{month:%Y-%m}", "regional_center": center, "status": status, "low": int(low),
                      "high": int(high), "suppressed": bool(suppressed)}
                     for month, center, status, low, high, suppressed in cursor.fetchall()]


def main():
    import fakesnow
    import snowflake.connector

    months, rejected = read_all(ROOT / "data" / "workbooks")
    with fakesnow.patch(), snowflake.connector.connect(database="navigator", schema="caseload") as connection:
        summary, rows = load(connection, months)
    summary = {"engine": "fakesnow (local Snowflake emulator)", "months": len(months), "first_month": f"{min(months):%Y-%m}",
               "last_month": f"{max(months):%Y-%m}", **summary, "rejected": rejected}
    (ROOT / "out" / "caseload.json").write_text("[\n" + ",\n".join(json.dumps(row) for row in rows) + "\n]\n")
    (ROOT / "out" / "load_report.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
