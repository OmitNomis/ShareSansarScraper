"""Build the download files from the CSV archive in docs/Data.

    python build_downloads.py

  docs/Data/list_of_csv_files.txt  every session CSV, newest first (the site reads it)
  docs/Data/combined_excel.xlsx    one worksheet per session, newest first

Both are generated at deploy time and are not committed. Numbers are written as
real numbers (the CSVs keep ShareSansar's "1,234.00" text), so the workbook
sorts and sums properly.
"""

import csv
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font

DATA_DIR = os.path.join("docs", "Data")
LIST_FILE = "list_of_csv_files.txt"
EXCEL_FILE = "combined_excel.xlsx"
SESSION_CSV = re.compile(r"^\d{4}_\d{2}_\d{2}\.csv$")
NUMBER = re.compile(r"^-?[\d,]*\.?\d+$")
TEXT_COLUMNS = {"Symbol"}


def session_files(data_dir=DATA_DIR):
    return sorted((f for f in os.listdir(data_dir) if SESSION_CSV.match(f)), reverse=True)


def to_value(raw):
    if NUMBER.match(raw):
        return float(raw.replace(",", ""))
    return raw


def write_list(files, data_dir=DATA_DIR):
    with open(os.path.join(data_dir, LIST_FILE), "w", encoding="utf-8") as fh:
        fh.write("".join(f + "\n" for f in files))


def write_excel(files, data_dir=DATA_DIR):
    wb = Workbook(write_only=True)
    bold = Font(bold=True)
    for name in files:
        ws = wb.create_sheet(title=name[:-4])
        ws.freeze_panes = "C2"
        with open(os.path.join(data_dir, name), encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader)
            head_cells = []
            for title in header:
                cell = WriteOnlyCell(ws, value=title)
                cell.font = bold
                head_cells.append(cell)
            ws.append(head_cells)
            numeric = [title not in TEXT_COLUMNS for title in header]
            for row in reader:
                ws.append([to_value(v) if numeric[i] else v for i, v in enumerate(row)])
    path = os.path.join(data_dir, EXCEL_FILE)
    wb.save(path + ".tmp")
    os.replace(path + ".tmp", path)
    return path


def main():
    files = session_files()
    if not files:
        print(f"no session CSVs in {DATA_DIR}", file=sys.stderr)
        return 1
    write_list(files)
    path = write_excel(files)
    print(f"{len(files)} sessions -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
