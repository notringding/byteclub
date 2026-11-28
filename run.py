"""
run.py - Starts the app. Used as the entry point when building the
Windows .exe with PyInstaller (see .github/workflows/ci.yml).

You can also run it directly:  python run.py --help
"""

from ipinfo_app.main import main

if __name__ == "__main__":
    main()
