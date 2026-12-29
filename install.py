"""Install this checkout as an isolated command using the project metadata."""

import shutil
import subprocess
from pathlib import Path


def main():
    existing = shutil.which("wopr")
    if existing:
        print(f"Found {existing}. Leaving it in place.")
        return 0
    uv = shutil.which("uv")
    if not uv:
        print("Install uv or use the virtual environment instructions in README.md.")
        return 1
    project = Path(__file__).resolve().parent
    print(f"Open WOPR  /  War Operation Plan Response\nSource: {project}")
    print("uv will install Open WOPR for this user and download Python 3.12 and packages as needed.")
    if input("Install the wopr command? [y/N] ").strip().lower() not in {"y", "yes"}:
        print("Installation cancelled.")
        return 0
    result = subprocess.run([uv, "tool", "install", "--python", "3.12", str(project)], check=False)
    if result.returncode:
        return result.returncode
    if not shutil.which("wopr"):
        print("Run uv tool update-shell and reopen your terminal to add the tool directory to PATH.")
    print("Run wopr to open the window or wopr --terminal for text mode.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
