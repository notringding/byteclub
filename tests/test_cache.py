"""
test_cache.py - Tests for the lookup cache in api.py.

Run from the project folder with:
    python -m unittest discover -v tests
"""

import unittest
from unittest import mock

from ipinfo_app import api

IPAPI_REPLY = {
    "ip": "1.1.1.1", "city": "Brisbane", "country_name": "Australia",
    "country_code": "AU", "org": "CLOUDFLARENET", "asn": "AS13335",
}


def fake_response(payload):
    response = mock.Mock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


class TestCache(unittest.TestCase):
    def setUp(self):
        api.clear_cache()

    @mock.patch("ipinfo_app.api.requests.get")
    def test_second_lookup_uses_cache(self, get):
        get.return_value = fake_response(IPAPI_REPLY)
        first = api.get_ip_details("1.1.1.1")
        second = api.get_ip_details("1.1.1.1")
        self.assertEqual(get.call_count, 1)  # only the first lookup called the API
        self.assertEqual(first["source"], "ipapi.co")
        self.assertEqual(second["source"], "ipapi.co (cached)")
        self.assertEqual(second["asn"], "AS13335")

    @mock.patch("ipinfo_app.api.requests.get")
    def test_different_ips_are_cached_separately(self, get):
        get.return_value = fake_response(IPAPI_REPLY)
        api.get_ip_details("1.1.1.1")
        api.get_ip_details("8.8.8.8")
        self.assertEqual(get.call_count, 2)

    @mock.patch("ipinfo_app.api.requests.get")
    def test_use_cache_false_calls_api_again(self, get):
        get.return_value = fake_response(IPAPI_REPLY)
        api.get_ip_details("1.1.1.1")
        api.get_ip_details("1.1.1.1", use_cache=False)
        self.assertEqual(get.call_count, 2)

    @mock.patch("ipinfo_app.api.time.monotonic")
    @mock.patch("ipinfo_app.api.requests.get")
    def test_old_results_expire(self, get, clock):
        get.return_value = fake_response(IPAPI_REPLY)
        clock.return_value = 1000
        api.get_ip_details("1.1.1.1")
        clock.return_value = 1000 + api.CACHE_SECONDS + 1  # just past the limit
        result = api.get_ip_details("1.1.1.1")
        self.assertEqual(get.call_count, 2)
        self.assertEqual(result["source"], "ipapi.co")

    @mock.patch("ipinfo_app.api.requests.get")
    def test_clear_cache(self, get):
        get.return_value = fake_response(IPAPI_REPLY)
        api.get_ip_details("1.1.1.1")
        api.clear_cache()
        api.get_ip_details("1.1.1.1")
        self.assertEqual(get.call_count, 2)

    @mock.patch("ipinfo_app.api.requests.get")
    def test_changing_result_does_not_change_cache(self, get):
        get.return_value = fake_response(IPAPI_REPLY)
        api.get_ip_details("1.1.1.1")
        cached = api.get_ip_details("1.1.1.1")
        cached["city"] = "changed"
        self.assertEqual(api.get_ip_details("1.1.1.1")["city"], "Brisbane")


if __name__ == "__main__":
    unittest.main()
