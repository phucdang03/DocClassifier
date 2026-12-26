"""Offline rehearsal. Never update DB rows, delete originals or switch live reads."""

import argparse

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import Document
from app.services.originals import S3, Disk, verify


def reconcile(db, source, dest, copy=False):
    rows = db.execute(
        select(Document.storage_path, Document.content_hash, Document.purge_pending).order_by(
            Document.id
        )
    ).all()
    if any(x.purge_pending for x in rows):
        raise RuntimeError("Finish pending deletions first")
    created = 0
    for name, checksum, _ in rows:
        data = verify(source.read(name), checksum)
        if copy:
            try:
                dest.create(name, data)
                created += 1
            except FileExistsError:
                pass
        verify(dest.read(name), checksum)
    return dict(verified=len(rows), created=created)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("direction", choices=["to-s3", "to-disk"])
    parser.add_argument("--copy", action="store_true")
    args = parser.parse_args()
    pair = (Disk(), S3())
    with SessionLocal() as db:
        print(reconcile(db, *(pair if args.direction == "to-s3" else pair[::-1]), copy=args.copy))


if __name__ == "__main__":
    main()
