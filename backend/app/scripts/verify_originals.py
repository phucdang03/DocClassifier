"""Fail closed before opening the staging API if the selected store is incomplete."""

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.models import Document
from app.services import originals


def check(db):
    store = originals.current()
    if isinstance(store, originals.S3):
        originals.role_client(settings.s3_region)
    count = 0
    for k, digest in db.execute(
        select(Document.storage_path, Document.content_hash).where(
            Document.purge_pending.is_(False)
        )
    ):
        originals.verify(store.read(k), digest)
        count += 1
    return count


if __name__ == "__main__":
    with SessionLocal() as session:
        print("Verified originals", check(session))
