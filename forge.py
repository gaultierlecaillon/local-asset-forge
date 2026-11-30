"""Run the kit from anywhere: python path/to/local-asset-forge/forge.py COMMAND ...  (Python 3.11 or newer)"""
import os
import sys

if sys.version_info < (3, 11):
    raise SystemExit("local-asset-forge needs Python 3.11 or newer. ComfyUI's own Python is new enough: "
                     "use forge.ps1, or run forge.py with it.")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assetforge.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
