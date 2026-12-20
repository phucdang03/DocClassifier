"""Generate URL-safe credentials for a new, independent Compose deployment."""

import os
import secrets
from pathlib import Path


def initialize(root: Path) -> bool:
    path = root / ".env.production"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(f"DC_DB_PASSWORD={secrets.token_hex(24)}\n")
        stream.write(f"DC_SECRET_KEY={secrets.token_hex(32)}\nDC_PORT=8080\n")
    return True


if __name__ == "__main__":
    created = initialize(Path(__file__).resolve().parents[1])
    print("Created .env.production" if created else "Kept existing .env.production")
