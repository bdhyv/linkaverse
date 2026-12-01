"""Allow running `python3 -m linkaverse`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
