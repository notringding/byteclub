# Byte Club – IP Address Information App

[![CI](https://github.com/notringding/byteclub/actions/workflows/ci.yml/badge.svg)](https://github.com/notringding/byteclub/actions/workflows/ci.yml)

A Python command-line application that shows a computer's **current public IPv4 and IPv6 addresses** together with their **geolocation, ISP, ASN, country code and timezone**. It was built for network technicians as a prototype for the engineering department.

DEVASC Project Activities 3 and 4 – **Option 2: New Application (IPv4/IPv6 Address Application)**, version 2.0
Team: **Byte Club** – University of Santo Tomas  
Repository: https://github.com/notringding/byteclub

## Features

| # | Feature | Why we added it |
|---|---------|-----------------|
| 1 | Shows public IPv4 **and** IPv6 side by side with a Connected / No connectivity status | Technicians often need to check whether a site has working IPv6 |
| 2 | Full details: city, region, country, country code, postal code, coordinates, timezone | Required by the project brief (geolocation and country code) |
| 3 | ISP / organization and **ASN** | Useful when troubleshooting routing or contacting the provider |
| 4 | Look up **any** IPv4/IPv6 address, with input validation | Lets technicians check addresses they see in logs, not only their own |
| 5 | Offline technical details: IPv4 binary form and class, IPv6 expanded/compressed form, address type (public, private, loopback, link-local, CGNAT, multicast) | Explains why a private address like 192.168.x.x cannot be geolocated |
| 6 | Google Maps link for the coordinates | Quick visual check of the location |
| 7 | Export the report to **JSON or TXT** in `reports/` (file name includes the IP, e.g. `ip_report_8-8-8-8_20261114_221500.json`) | So results can be attached to tickets or documentation |
| 8 | Color-coded tables (colorama + tabulate) | Easier to read than plain print statements |
| 9 | **Fallback API**: if ipapi.co fails or is rate-limited, ipwho.is is used | ipapi.co's free tier has a daily limit |
| 10 | Command-line options (`--ip`, `--me`, `--export`, `--subnet`, `--file`, `--no-cache`) | Lets the app be used in scripts without the menu |
| 11 | **Subnet calculator** (v2.0): network, broadcast, netmask, wildcard, host range and host count from `192.168.1.10/24` or `192.168.1.10 255.255.255.0` | Technicians do this every day when configuring routers and firewalls |
| 12 | **Bulk lookup** (v2.0) from a `.txt` or `.csv` file (up to 100 addresses), saved as a CSV report | Checking many addresses from a log one by one was too slow |
| 13 | **Lookup cache** (v2.0): results are kept for 10 minutes | Repeated lookups no longer use up the free API limits |
| 14 | **Windows .exe** (v2.0) built automatically by the CI/CD pipeline | Technicians without Python can still use the app |

## APIs used

All are free and need **no API key**.

| API | Used for | Endpoint |
|-----|----------|----------|
| ipify | Public IPv4 | `https://api.ipify.org?format=json` |
| ipify | Public IPv6 | `https://api6.ipify.org?format=json` |
| ipapi.co | IP details (primary) | `https://ipapi.co/<ip>/json/` |
| ipwho.is | IP details (fallback) | `https://ipwho.is/<ip>` |

## Setup and running

Requires **Python 3.10+**. Or download the Windows `.exe` from the latest successful run in the **Actions** tab (artifact `byteclub-ipinfo-windows`).

```bash
git clone https://github.com/notringding/byteclub.git
cd byteclub
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

python -m ipinfo_app.main                       # interactive menu
python -m ipinfo_app.main --me                  # my public IP details
python -m ipinfo_app.main --ip 8.8.8.8          # look up one address
python -m ipinfo_app.main --me --export json    # save the report to reports/
python -m ipinfo_app.main --subnet 10.0.0.70/26 # subnet calculator
python -m ipinfo_app.main --file ips.txt        # bulk lookup, saved to reports/ as CSV
```

Bulk lookup files: a `.txt` file with one address per line (lines starting with `#` are skipped), or a `.csv` file with a column named `ip` (otherwise the first column is used).

Run the same checks as the CI pipeline before you push (no internet needed, the API replies are mocked):

```bash
pip install -r requirements-dev.txt
flake8 .
python -m unittest discover -v tests
```

## CI/CD pipeline (GitHub Actions)

Defined in `.github/workflows/ci.yml`.

| Job | Runs when | What it does |
|-----|-----------|--------------|
| **Lint and test** | Every push to any branch, and every pull request into `main` | Installs the requirements, checks code style with `flake8`, and runs all unit tests on Python 3.10, 3.11 and 3.12 |
| **Build Windows executable** | Only after a merge into `main`, and only if all test jobs passed | Builds `byteclub-ipinfo.exe` with PyInstaller, checks that it starts, and uploads it as a downloadable artifact |

`main` is protected: a pull request can only be merged after the three **Lint and test** checks pass and a reviewer approves it.

## Project structure

```
byteclub/
├── ipinfo_app/
│   ├── main.py      # entry point: menu, command-line options, program flow
│   ├── api.py       # all REST API calls (ipify, ipapi.co, ipwho.is) and the lookup cache
│   ├── display.py   # banner, menu, colored tables, messages
│   ├── subnet.py    # subnet calculator (offline)
│   ├── bulk.py      # bulk lookup from TXT/CSV files and CSV export
│   └── utils.py     # offline helpers: validation, classification, export
├── tests/
│   ├── test_app.py     # validation, classification, API fallback, export
│   ├── test_cache.py   # lookup cache
│   ├── test_subnet.py  # subnet calculator
│   ├── test_bulk.py    # bulk lookup
│   └── test_main.py    # menu and command-line options
├── .github/workflows/ci.yml  # CI/CD pipeline
├── run.py                    # entry point for the .exe build
├── setup.cfg                 # flake8 settings
├── requirements.txt
├── requirements-dev.txt      # tools used by the pipeline (flake8)
└── README.md
```

How the parts work together: `main.py` asks `api.py` for online data, asks `utils.py` to validate, classify and export, and passes everything to `display.py` to print. Every API reply is converted to **one standard dictionary** (`ip, city, region, country, country_code, postal, latitude, longitude, timezone, isp, asn, source`), so a new API can be added without touching the display code.

## How to continue this project (for another team)

- **Add a new data source:** write a `_from_<name>(ip)` function in `api.py` that returns the standard dictionary, then add it to the tuple in `get_ip_details()`.
- **Add a new field:** add the key in each `_from_...` function and one row in `display.show_details()`.
- **Add a menu option:** add a row in `display.menu()` and an `elif` branch in `main.interactive()`.
- **Add a new feature module:** put it in `ipinfo_app/`, add its tests in a new `tests/test_<name>.py`, and connect it in `main.py` (menu and/or command-line option).
- Run `flake8 .` and the tests before pushing. The pipeline runs the same checks, and a pull request can't be merged until they pass.

## Backlog (future enhancements)

Done in version 2.0 (Project Activity 4): subnet calculator, bulk lookup from a file, lookup cache, and the Windows `.exe` built by the pipeline.

Still open:

1. GUI version (Tkinter or a small Flask web page)
2. Reverse DNS (PTR) lookup and WHOIS summary
3. IP reputation / blacklist check (e.g. AbuseIPDB, needs a free API key)
4. Show the location on an embedded map instead of a link
5. Ping / traceroute to the looked-up address
6. Publish the `.exe` as a GitHub Release when a version tag is pushed

## Team and Git workflow

| Member | Role | Branch | Main files |
|--------|------|--------|-----------|
| John Edcel B. Lansigan | Scrum Leader / integration | `feature/integration` | `main.py`, `display.py` menu, README, `test_main.py` |
| Lorenz James M. Morales | Developer (API) / Recorder | `feature/lookup-cache` | `api.py`, `test_cache.py` |
| Marc Jherald V. Marcelo | Developer (UI / output) | `feature/subnet-calculator` | `subnet.py`, `display.py`, `test_subnet.py` |
| Miguel Andre F. Naguit | QA Tester / CI pipeline | `ci/github-actions` | `.github/workflows/ci.yml`, `setup.cfg`, `run.py` |
| Lee Joseph J. Caceres | QA Tester (troubleshooting, error handling) | `feature/bulk-lookup` | `bulk.py`, `test_bulk.py` |

Branch names above are from Project Activity 4.

1. Never commit directly to `main`. Create a branch from `main` for your task.
2. Commit small changes with clear messages, e.g. `Add ipwho.is fallback to api.py`.
3. Push the branch and open a **pull request** into `main`.
4. The CI pipeline must pass (green check) and one reviewer must approve. The scrum leader merges after that.
5. Report bugs and track tasks with **GitHub Issues**.
