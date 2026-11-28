"""
subnet.py - Subnet calculator (offline, no API needed).

Owner: Marc Jherald V. Marcelo (Developer)

Accepts an address with a prefix or a subnet mask, for example:
    192.168.1.10/24
    192.168.1.10 255.255.255.0
    10.0.0.0/8
    2001:db8::1/64

and returns the network details a technician usually needs:
network and broadcast address, netmask, wildcard mask, first and last
usable host, and how many hosts fit in the subnet.
"""

import ipaddress

from . import utils


class SubnetError(ValueError):
    """Raised when the text is not a valid address with a prefix or mask."""


def parse(text):
    """Turn user input into an ipaddress interface (address + network).

    A space between the address and the mask is treated like "/",
    so "192.168.1.10 255.255.255.0" works the same as "192.168.1.10/24".
    """
    if not text or not text.strip():
        raise SubnetError("No subnet entered. Example: 192.168.1.10/24")
    cleaned = "/".join(text.split())
    if "/" not in cleaned:
        raise SubnetError("Add a prefix or a mask, e.g. 192.168.1.10/24 or 192.168.1.10 255.255.255.0")
    try:
        return ipaddress.ip_interface(cleaned)
    except ValueError:
        raise SubnetError(f"'{text.strip()}' is not a valid address with a prefix or mask.") from None


def usable_hosts(network):
    """Return (first host, last host, number of usable hosts) for a network.

    IPv4 normally loses two addresses (network and broadcast). The exceptions
    are /31 (point-to-point links, RFC 3021: both addresses usable) and /32
    (a single host). IPv6 has no broadcast address, so every address counts.
    """
    if network.version == 6 or network.prefixlen >= 31:
        return network[0], network[-1], network.num_addresses
    return network[1], network[-2], network.num_addresses - 2


def subnet_info(text):
    """Return a dictionary of subnet details for the given input text."""
    interface = parse(text)
    network = interface.network
    first, last, hosts = usable_hosts(network)

    info = {
        "Address": str(interface.ip),
        "Network": f"{network.network_address}/{network.prefixlen}",
        "Netmask": str(network.netmask),
        "Wildcard mask": str(network.hostmask),
    }
    if network.version == 4:
        info["Broadcast"] = str(network.broadcast_address)
    info.update({
        "First usable host": str(first),
        "Last usable host": str(last),
        "Usable hosts": f"{hosts:,}",
        "Total addresses": f"{network.num_addresses:,}",
        "Type": utils.classify_ip(interface.ip),
    })
    return info
