"""
test_subnet.py - Tests for the subnet calculator (subnet.py).

Run from the project folder with:
    python -m unittest discover -v tests
"""

import unittest

from ipinfo_app import subnet


class TestSubnetIPv4(unittest.TestCase):
    def test_slash_24(self):
        info = subnet.subnet_info("192.168.1.10/24")
        self.assertEqual(info["Network"], "192.168.1.0/24")
        self.assertEqual(info["Netmask"], "255.255.255.0")
        self.assertEqual(info["Wildcard mask"], "0.0.0.255")
        self.assertEqual(info["Broadcast"], "192.168.1.255")
        self.assertEqual(info["First usable host"], "192.168.1.1")
        self.assertEqual(info["Last usable host"], "192.168.1.254")
        self.assertEqual(info["Usable hosts"], "254")
        self.assertEqual(info["Type"], "Private (RFC 1918 / ULA)")

    def test_mask_instead_of_prefix(self):
        # "address mask" should give the same result as "address/prefix"
        self.assertEqual(subnet.subnet_info("192.168.1.10 255.255.255.0"),
                         subnet.subnet_info("192.168.1.10/24"))

    def test_slash_26(self):
        info = subnet.subnet_info("10.0.0.70/26")
        self.assertEqual(info["Network"], "10.0.0.64/26")
        self.assertEqual(info["Broadcast"], "10.0.0.127")
        self.assertEqual(info["Usable hosts"], "62")

    def test_large_network_uses_commas(self):
        self.assertEqual(subnet.subnet_info("10.0.0.0/8")["Usable hosts"], "16,777,214")

    def test_slash_31_point_to_point(self):
        # RFC 3021: both addresses of a /31 are usable
        info = subnet.subnet_info("203.0.113.0/31")
        self.assertEqual(info["Usable hosts"], "2")
        self.assertEqual(info["First usable host"], "203.0.113.0")
        self.assertEqual(info["Last usable host"], "203.0.113.1")

    def test_slash_32_single_host(self):
        info = subnet.subnet_info("8.8.8.8/32")
        self.assertEqual(info["Usable hosts"], "1")
        self.assertEqual(info["Type"], "Public (global)")


class TestSubnetIPv6(unittest.TestCase):
    def test_slash_64(self):
        info = subnet.subnet_info("2001:db8::1/64")
        self.assertEqual(info["Network"], "2001:db8::/64")
        self.assertNotIn("Broadcast", info)  # IPv6 has no broadcast address
        self.assertEqual(info["Total addresses"], "18,446,744,073,709,551,616")


class TestSubnetErrors(unittest.TestCase):
    def test_bad_input(self):
        for bad in ("", "   ", "192.168.1.10", "192.168.1.10/33", "abc/24", "192.168.1.10 255.0.255.0"):
            with self.assertRaises(subnet.SubnetError, msg=bad):
                subnet.subnet_info(bad)


if __name__ == "__main__":
    unittest.main()
