"""Companion console program, sharing the GUI install's libraries."""
from multiprocessing import freeze_support

if __name__ == "__main__":
    freeze_support()
    from paperwork.cli import main
    raise SystemExit(main())
