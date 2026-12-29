"""Rebuild public wiki41 or wiki42 excerpts outside Git. Optional dependency: lxml."""

import argparse
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://vi.wikipedia.org"
AGENT = "DocClassifier-Evaluation/1.0 (https://github.com/phucdang03/DocClassifier)"


def excerpt(raw):
    from lxml import html

    tree = html.fromstring(raw)
    paragraphs = [
        " ".join(p.text_content().split())
        for p in tree.xpath('//*[@id="mw-content-text"]//p[not(ancestor::table)]')
    ]
    return "\n".join(p for p in paragraphs if len(p) > 40)[:1800].encode()


def fetch(item):
    revision = item["revision"]
    if not re.fullmatch("[0-9]+", revision):
        raise ValueError("Invalid revision")
    title = quote(item["requested"].replace(" ", "_"), safe="")
    for url in (f"{HOST}/wiki/{title}", f"{HOST}/w/index.php?oldid={revision}"):
        time.sleep(1)
        try:
            with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=25) as response:
                raw = response.read(8000000).decode()
        except URLError:
            continue
        page = re.search(r'"wgRevisionId":(\d+)', raw)
        if page and page[1] == revision:
            text = excerpt(raw)
            if hashlib.sha256(text).hexdigest() == item["sha256"]:
                return text
    raise ValueError(f"Could not reproduce {item['file']} from revision {revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sprint", type=int, choices=(41, 42), default=41)
    args = parser.parse_args()
    root = args.folder.resolve()
    if root.is_relative_to(ROOT):
        parser.error("Choose a directory outside the checkout")
    root.mkdir(parents=True, exist_ok=True)
    manifest = ROOT / f"scripts/fixtures/wiki{args.sprint}.json"
    for i, item in enumerate(json.loads(manifest.read_text(encoding="utf8"))):
        target = root / f"{i:03}.txt"
        if target.is_symlink() or target.name != item["file"]:
            raise ValueError("Invalid file")
        if target.exists():
            if (
                not target.is_file()
                or hashlib.sha256(target.read_bytes()).hexdigest() != item["sha256"]
            ):
                raise ValueError(f"Existing file differs: {target.name}")
            continue
        raw = fetch(item)
        with target.open("xb") as out:
            out.write(raw)
    print("All public excerpts verified")


if __name__ == "__main__":
    main()
