"""Run the bundled CLI using only the installed skill and its Python environment."""

import logging
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in {"preview", "train"}:
        raise SystemExit("Usage: python -I -B scripts/run.py {preview,train} --help")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    logging.disable(logging.CRITICAL)
    if sys.argv[1] == "preview":
        from app.scripts.local_preview import main as command
    else:
        from app.scripts.local_model import main as command
    return command(sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
