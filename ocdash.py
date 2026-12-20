#!/usr/bin/env python3
import os
import sys
import shutil
import subprocess

from db import SessionDB, DB_PATH
from settings import Settings
from ui import Dashboard

APP_NAME = "ocdash"
VERSION = "2.0.0"


def check_prereqs():
    if not os.path.exists(DB_PATH):
        print(f"Error: opencode database not found at:")
        print(f"  {DB_PATH}")
        print()
        print("Make sure opencode is installed and you've")
        print("used it at least once before running ocdash.")
        sys.exit(1)

    opencode_path = shutil.which("opencode")
    if opencode_path is None:
        print("Error: opencode binary not found in PATH.")
        print()
        print("Install opencode from https://opencode.ai")
        sys.exit(1)

    try:
        subprocess.run(["opencode", "--version"], capture_output=True, text=True, check=False)
    except OSError as exc:
        message = str(exc)
        if getattr(exc, "winerror", None) == 4551 or "Application Control policy" in message:
            print("Error: Windows blocked the opencode executable with an Application Control policy.")
            print()
            print("This is usually caused by AppLocker / WDAC / Defender policy on the machine.")
            print("Please allow the official opencode binary to run or ask your administrator to approve it.")
            sys.exit(1)
        print(f"Error: Unable to launch opencode: {message}")
        sys.exit(1)


def main():
    if "--version" in sys.argv:
        print(f"{APP_NAME} {VERSION}")
        sys.exit(0)
    if "--help" in sys.argv or "-h" in sys.argv:
        print(f"Usage: {APP_NAME}")
        print()
        print("Graphical session browser for opencode.")
        print("Uses opencode's SQLite database to list, search,")
        print("resume, export, and delete sessions.")
        print()
        print("Options:")
        print("  --help, -h    Show this help")
        print("  --version     Print version")
        print("  --db          Print database path")
        print("  --check       Verify prerequisites")
        sys.exit(0)
    if "--db" in sys.argv:
        print(DB_PATH)
        sys.exit(0)
    if "--check" in sys.argv:
        check_prereqs()
        print("All prerequisites met.")
        sys.exit(0)

    check_prereqs()
    db_path = os.environ.get("OPENCODE_DB", DB_PATH)
    db = SessionDB(db_path)
    settings = Settings()
    Dashboard(db=db, settings=settings).run()


if __name__ == "__main__":
    main()
