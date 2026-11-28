"""
display.py - Everything the user sees: banner, colors, tables and menu.

Owner: Marc Jherald V. Marcelo (Developer)

Uses:
    * colorama - colored text that also works in the Windows terminal
    * tabulate - neat, aligned tables
"""

from colorama import Fore, Style, init
from tabulate import tabulate

init(autoreset=True)  # resets the color after every print (needed on Windows)

TABLE_STYLE = "rounded_outline"
NOT_AVAILABLE = Fore.LIGHTBLACK_EX + "Not available" + Style.RESET_ALL


VERSION = "2.0"


def banner():
    """Print the app title and a one-line hint on how to use it."""
    line = "=" * 52
    print(Fore.CYAN + line)
    print(Fore.CYAN + Style.BRIGHT + f"   BYTE CLUB  |  IP Address Information App  v{VERSION}")
    print(Fore.CYAN + "   Public IPv4 / IPv6, geolocation, ISP, ASN and subnets")
    print(Fore.CYAN + line)
    print(Fore.LIGHTBLACK_EX + "   Tip: run with --help to see the command-line options.")


def _type_color(value):
    """Color the address type: green = public, yellow = private/special-use."""
    color = Fore.GREEN if str(value).startswith("Public") else Fore.YELLOW
    return color + str(value) + Style.RESET_ALL


def _section(title):
    """Print a small colored heading above a table."""
    print()
    print(Fore.CYAN + Style.BRIGHT + f"-- {title} --")


def menu():
    """Print the main menu and return the user's choice as a string."""
    options = [
        ["1", "Show my public IPv4 and IPv6 addresses"],
        ["2", "Show full details of my public IP"],
        ["3", "Look up any IP address"],
        ["4", "Subnet calculator"],
        ["5", "Bulk lookup from a TXT / CSV file"],
        ["6", "Export the last report (JSON / TXT)"],
        ["7", "Exit"],
    ]
    print()
    print(tabulate(options, headers=["#", "Option"], tablefmt=TABLE_STYLE))
    return input(Fore.YELLOW + "Choose an option (1-7): " + Style.RESET_ALL).strip()


def _value(value):
    """Show 'Not available' in gray instead of None or an empty string."""
    return NOT_AVAILABLE if value in (None, "") else value


def show_addresses(ipv4, ipv6):
    """Print the IPv4/IPv6 summary table with a green or red status column."""
    rows = []
    for label, address in (("IPv4", ipv4), ("IPv6", ipv6)):
        status = Fore.GREEN + "Connected" if address else Fore.RED + "No connectivity"
        rows.append([label, _value(address), status + Style.RESET_ALL])
    _section("Public IP addresses")
    print(tabulate(rows, headers=["Version", "Public address", "Status"], tablefmt=TABLE_STYLE))
    if not ipv6:
        info("No IPv6 address found. Your ISP or network may not support IPv6 yet.")


def show_details(details, technical, map_url=None):
    """Print the full details table for one IP address."""
    # The address type gets its own color so private/CGNAT addresses stand out.
    technical_rows = [
        [key, _type_color(value) if key == "Type" else value]
        for key, value in technical.items()
    ]
    rows = [
        ["IP address", _value(details.get("ip"))],
        *technical_rows,
        ["City", _value(details.get("city"))],
        ["Region", _value(details.get("region"))],
        ["Country", _value(details.get("country"))],
        ["Country code", _value(details.get("country_code"))],
        ["Postal code", _value(details.get("postal"))],
        ["Coordinates", _value(_coords(details))],
        ["Timezone", _value(details.get("timezone"))],
        ["ISP / Organization", _value(details.get("isp"))],
        ["ASN", _value(details.get("asn"))],
        ["Map", _value(Fore.CYAN + map_url + Style.RESET_ALL if map_url else None)],
    ]
    _section(f"Details for {details.get('ip', 'this address')}")
    print(tabulate(rows, headers=[Fore.CYAN + "Field", "Value" + Style.RESET_ALL], tablefmt=TABLE_STYLE))
    print(Fore.LIGHTBLACK_EX + f"Data source: {details.get('source', 'unknown')}")


def _coords(details):
    lat, lon = details.get("latitude"), details.get("longitude")
    return f"{lat}, {lon}" if lat is not None and lon is not None else None


def show_subnet(info_rows):
    """Print the subnet calculator result as a table.

    The network, broadcast and host range are highlighted because those
    are the values technicians copy into router and firewall configs.
    """
    highlight = ("Network", "Broadcast", "First usable host", "Last usable host")
    rows = []
    for field, value in info_rows.items():
        if field == "Type":
            value = _type_color(value)
        elif field in highlight:
            value = Fore.CYAN + str(value) + Style.RESET_ALL
        rows.append([field, value])
    _section(f"Subnet {info_rows.get('Network', '')}")
    print(tabulate(rows, headers=["Field", "Value"], tablefmt=TABLE_STYLE))


def progress(done, total, ip):
    """Show bulk lookup progress on one line, e.g. [3/10] 8.8.8.8"""
    end = "\n" if done == total else ""
    print(f"\r{Fore.LIGHTBLACK_EX}[{done}/{total}] {ip:<40}{Style.RESET_ALL}", end=end, flush=True)


def show_bulk(rows):
    """Print a short summary table of a bulk lookup (the CSV has every column)."""
    table = []
    for row in rows:
        result = Fore.RED + row["error"][:40] + Style.RESET_ALL if row["error"] else _value(row["isp"])
        table.append([row["ip"], _type_color(row["type"]), _value(row["country_code"]),
                      result, _value(row["asn"])])
    _section(f"Bulk lookup: {len(rows)} addresses")
    print(tabulate(table, headers=["IP address", "Type", "Country", "ISP / Error", "ASN"],
                   tablefmt=TABLE_STYLE))


def success(message):
    print(Fore.GREEN + "[OK] " + message)


def info(message):
    print(Fore.YELLOW + "[i] " + message)


def error(message):
    print(Fore.RED + "[!] " + message)
