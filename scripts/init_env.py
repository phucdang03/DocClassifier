"""Create a local Compose .env without overwriting an existing setup."""

import os
import secrets
from pathlib import Path


def initialize(root):
    target = root / ".env"
    if target.exists():
        return False
    template = (root / ".env.example").read_text(encoding="utf-8-sig")
    if template.count("change_me") != 2 or template.count("replace_with_a_long_random_string") != 1:
        raise ValueError("Unexpected .env.example placeholders")
    text = template.replace("change_me", secrets.token_hex(24)).replace(
        "replace_with_a_long_random_string", secrets.token_hex(32)
    )
    try:
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
    return True


if __name__ == "__main__":
    print(
        "Created .env" if initialize(Path(__file__).resolve().parents[1]) else "Kept existing .env"
    )
