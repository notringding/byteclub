"""
bulk.py - Look up many IP addresses from a TXT or CSV file.

Owner: Lee Joseph J. Caceres (QA / error handling)

Input file:
    * .txt - one address per line. Blank lines and lines starting with # are skipped.
    * .csv - uses the column named "ip" (or "address"); if there is no such
             header, the first column is used.

Output:
    * a list of result rows (one per address), and
    * export_csv() saves them to reports/bulk_report_<date>_<time>.csv

Public addresses are looked up with api.get_ip_details() (cached, with
the ipwho.is fallback). Private and other non-public addresses are not
sent to the APIs; only their address type is filled in.
"""

import csv
import time
from datetime import datetime
from pathlib import Path

from . import api, utils

MAX_ADDRESSES = 100  # free APIs allow roughly 1,000 lookups a day, so keep files small
DELAY_SECONDS = 1.0  # wait between API calls so we don't get rate-limited
COLUMNS = ["ip", "type", "city", "region", "country", "country_code",
           "timezone", "isp", "asn", "source", "error"]


class BulkError(Exception):
    """Raised when the input file can't be used."""


def read_addresses(path):
    """Read a TXT or CSV file and return (valid_addresses, invalid_entries).

    Duplicates are removed (first one kept) so the same IP is not looked up twice.
    """
    path = Path(path)
    if not path.is_file():
        raise BulkError(f"File not found: {path}")
    try:
        text = path.read_text(encoding="utf-8-sig")  # utf-8-sig also handles Excel's BOM
    except (OSError, UnicodeDecodeError) as exc:
        raise BulkError(f"Could not read {path.name}: {exc}") from None

    entries = _from_csv(text) if path.suffix.lower() == ".csv" else _from_txt(text)

    valid, invalid, seen = [], [], set()
    for entry in entries:
        ip = utils.validate_ip(entry)
        if ip is None:
            invalid.append(entry)
        elif str(ip) not in seen:
            seen.add(str(ip))
            valid.append(str(ip))
    if not valid:
        raise BulkError(f"No valid IP addresses found in {path.name}.")
    if len(valid) > MAX_ADDRESSES:
        raise BulkError(f"{len(valid)} addresses found; the limit is {MAX_ADDRESSES} per file.")
    return valid, invalid


def _from_txt(text):
    lines = (line.strip() for line in text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def _from_csv(text):
    rows = [row for row in csv.reader(text.splitlines()) if any(cell.strip() for cell in row)]
    if not rows:
        return []
    header = [cell.strip().lower() for cell in rows[0]]
    for name in ("ip", "address", "ip address"):
        if name in header:
            col = header.index(name)
            return [row[col].strip() for row in rows[1:] if len(row) > col and row[col].strip()]
    # No header we recognize: use the first column of every row.
    return [row[0].strip() for row in rows if row[0].strip()]


def lookup_all(addresses, delay=DELAY_SECONDS, progress=None):
    """Look up every address and return a list of result rows (dictionaries).

    A failed lookup does not stop the run: its "error" column is filled in
    and the next address is tried. `progress(done, total, ip)` is called
    after each address so the menu can show how far along it is.
    """
    rows = []
    for done, ip in enumerate(addresses, start=1):
        row = {column: "" for column in COLUMNS}
        row["ip"] = ip
        row["type"] = utils.classify_ip(ip)
        if utils.validate_ip(ip).is_global:
            try:
                details = api.get_ip_details(ip)
                for column in COLUMNS[2:-1]:
                    row[column] = details.get(column) or ""
                if delay and "cached" not in row["source"]:
                    time.sleep(delay)
            except api.APIError as exc:
                row["error"] = str(exc)
        else:
            row["source"] = "offline"
        rows.append(row)
        if progress:
            progress(done, len(addresses), ip)
    return rows


def export_csv(rows, folder="reports"):
    """Save the result rows to reports/bulk_report_<date>_<time>.csv and return the path."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"bulk_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    # newline="" stops Windows from adding blank lines between rows
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path
