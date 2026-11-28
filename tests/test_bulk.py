"""
test_bulk.py - Tests for bulk lookup from a file (bulk.py).

Run from the project folder with:
    python -m unittest discover -v tests

The API is mocked, so these tests don't need internet.
"""

import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ipinfo_app import api, bulk

GOOGLE = {"ip": "8.8.8.8", "city": "Mountain View", "country": "United States",
          "country_code": "US", "isp": "GOOGLE", "asn": "AS15169", "source": "ipapi.co"}


class BulkTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path


class TestReadAddresses(BulkTestCase):
    def test_txt_skips_blanks_comments_and_duplicates(self):
        path = self.write("ips.txt", "# office routers\n8.8.8.8\n\n1.1.1.1\n8.8.8.8\n")
        valid, invalid = bulk.read_addresses(path)
        self.assertEqual(valid, ["8.8.8.8", "1.1.1.1"])
        self.assertEqual(invalid, [])

    def test_txt_reports_invalid_lines(self):
        path = self.write("ips.txt", "8.8.8.8\nnot-an-ip\n300.1.1.1\n")
        valid, invalid = bulk.read_addresses(path)
        self.assertEqual(valid, ["8.8.8.8"])
        self.assertEqual(invalid, ["not-an-ip", "300.1.1.1"])

    def test_csv_with_ip_header(self):
        path = self.write("log.csv", "time,ip,action\n10:00,8.8.8.8,allow\n10:01,10.0.0.5,deny\n")
        valid, _ = bulk.read_addresses(path)
        self.assertEqual(valid, ["8.8.8.8", "10.0.0.5"])

    def test_csv_without_header_uses_first_column(self):
        path = self.write("list.csv", "8.8.8.8,dns\n1.1.1.1,dns\n")
        valid, _ = bulk.read_addresses(path)
        self.assertEqual(valid, ["8.8.8.8", "1.1.1.1"])

    def test_missing_file(self):
        with self.assertRaises(bulk.BulkError):
            bulk.read_addresses(self.folder / "missing.txt")

    def test_file_with_no_valid_addresses(self):
        with self.assertRaises(bulk.BulkError):
            bulk.read_addresses(self.write("bad.txt", "hello\nworld\n"))

    def test_too_many_addresses(self):
        lines = "\n".join(f"10.0.{i // 256}.{i % 256}" for i in range(bulk.MAX_ADDRESSES + 1))
        with self.assertRaises(bulk.BulkError):
            bulk.read_addresses(self.write("big.txt", lines))


class TestLookupAll(BulkTestCase):
    @mock.patch("ipinfo_app.bulk.api.get_ip_details", return_value=GOOGLE)
    def test_public_address_is_looked_up(self, get_details):
        rows = bulk.lookup_all(["8.8.8.8"], delay=0)
        self.assertEqual(rows[0]["asn"], "AS15169")
        self.assertEqual(rows[0]["type"], "Public (global)")
        get_details.assert_called_once_with("8.8.8.8")

    @mock.patch("ipinfo_app.bulk.api.get_ip_details")
    def test_private_address_is_not_sent_to_api(self, get_details):
        rows = bulk.lookup_all(["192.168.1.10"], delay=0)
        get_details.assert_not_called()
        self.assertEqual(rows[0]["source"], "offline")

    @mock.patch("ipinfo_app.bulk.api.get_ip_details", side_effect=api.APIError("rate limited"))
    def test_failed_lookup_does_not_stop_the_run(self, _get_details):
        rows = bulk.lookup_all(["8.8.8.8", "10.0.0.5"], delay=0)
        self.assertEqual(len(rows), 2)
        self.assertIn("rate limited", rows[0]["error"])
        self.assertEqual(rows[1]["source"], "offline")

    @mock.patch("ipinfo_app.bulk.time.sleep")
    @mock.patch("ipinfo_app.bulk.api.get_ip_details", return_value=GOOGLE)
    def test_waits_between_api_calls(self, _get_details, sleep):
        bulk.lookup_all(["8.8.8.8", "8.8.4.4"], delay=1.0)
        self.assertEqual(sleep.call_count, 2)

    @mock.patch("ipinfo_app.bulk.api.get_ip_details", return_value=GOOGLE)
    def test_progress_is_reported(self, _get_details):
        calls = []
        bulk.lookup_all(["8.8.8.8", "10.0.0.5"], delay=0, progress=lambda *a: calls.append(a))
        self.assertEqual(calls, [(1, 2, "8.8.8.8"), (2, 2, "10.0.0.5")])


class TestExport(BulkTestCase):
    def test_export_csv(self):
        rows = [{column: "" for column in bulk.COLUMNS} | {"ip": "8.8.8.8", "asn": "AS15169"}]
        path = bulk.export_csv(rows, self.folder)
        with path.open(newline="", encoding="utf-8") as handle:
            saved = list(csv.DictReader(handle))
        self.assertEqual(saved[0]["ip"], "8.8.8.8")
        self.assertEqual(saved[0]["asn"], "AS15169")
        self.assertTrue(path.name.startswith("bulk_report_"))


if __name__ == "__main__":
    unittest.main()
