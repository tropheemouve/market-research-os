"""`python -m mros` — used by scripts/mros, so the plugin runs without being installed as a package."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
