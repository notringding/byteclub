"""
test_main.py - Integration tests for the menu and command-line options (main.py).

Run from the project folder with:
    python -m unittest discover -v tests

These check that each option reaches the right module. The modules
themselves are tested in their own test files.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ipinfo_app import api, main


def run_with_args(*args):
    with mock.patch("sys.argv", ["ipinfo_app", *args]):
        main.main()


class TestCommandLine(unittest.TestCase):
    @mock.patch("ipinfo_app.main.display.show_subnet")
    def test_subnet_option(self, show_subnet):
        run_with_args("--subnet", "192.168.1.10/24")
        info = show_subnet.call_args.args[0]
        self.assertEqual(info["Network"], "192.168.1.0/24")

    @mock.patch("ipinfo_app.main.display.error")
    def test_bad_subnet_shows_error(self, error):
        run_with_args("--subnet", "192.168.1.10")
        error.assert_called_once()

    @mock.patch("ipinfo_app.main.display.show_bulk")
    @mock.patch("ipinfo_app.main.bulk.export_csv", return_value=Path("reports/bulk.csv"))
    @mock.patch("ipinfo_app.main.bulk.lookup_all")
    def test_file_option(self, lookup_all, export_csv, show_bulk):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ips.txt"
            path.write_text("10.0.0.5\n192.168.1.1\n", encoding="utf-8")
            run_with_args("--file", str(path))
        self.assertEqual(lookup_all.call_args.args[0], ["10.0.0.5", "192.168.1.1"])
        export_csv.assert_called_once()
        show_bulk.assert_called_once()

    @mock.patch("ipinfo_app.main.display.error")
    def test_missing_file_shows_error(self, error):
        run_with_args("--file", "does-not-exist.txt")
        error.assert_called_once()

    @mock.patch("ipinfo_app.main.show_report")
    def test_no_cache_option(self, _show_report):
        saved = api.CACHE_SECONDS
        try:
            run_with_args("--ip", "8.8.8.8", "--no-cache")
            self.assertEqual(api.CACHE_SECONDS, 0)
        finally:
            api.CACHE_SECONDS = saved


class TestMenu(unittest.TestCase):
    @mock.patch("ipinfo_app.main.display.show_subnet")
    @mock.patch("builtins.input", side_effect=["4", "10.0.0.70/26", "7"])
    def test_menu_subnet_then_exit(self, _input, show_subnet):
        run_with_args()
        self.assertEqual(show_subnet.call_args.args[0]["Broadcast"], "10.0.0.127")

    @mock.patch("ipinfo_app.main.display.error")
    @mock.patch("builtins.input", side_effect=["9", "7"])
    def test_menu_rejects_unknown_option(self, _input, error):
        run_with_args()
        error.assert_called_once_with("Please enter a number from 1 to 7.")


if __name__ == "__main__":
    unittest.main()
