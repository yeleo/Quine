"""Module entrypoint for `python -m quine_belief`."""

import sys

from quine_belief.cli.main import entrypoint

if __name__ == "__main__":
    sys.exit(entrypoint())
