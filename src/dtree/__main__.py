"""Module entrypoint for `python -m dtree`."""

import sys

from dtree.cli.main import entrypoint

if __name__ == "__main__":
    sys.exit(entrypoint())
