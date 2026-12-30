"""
Installs the dependencies and starts the app.

Usage:
    python scripts/setup_run.py
"""
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main():
    print("Installing dependencies...")
    install = [sys.executable, "-m", "pip", "install", "--quiet", "-r", "requirements.txt"]
    if subprocess.run(install, cwd=PROJECT_ROOT).returncode != 0:
        sys.exit("Could not install the dependencies. See the pip error above.")

    print("Starting the app. Press Ctrl + C to stop it.")
    try:
        subprocess.run([sys.executable, "RunApp.py"], cwd=PROJECT_ROOT)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
