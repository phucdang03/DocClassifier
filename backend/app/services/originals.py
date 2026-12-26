"""Private document originals. Keys are independent of filenames and storage backend."""

import base64
import hashlib
import re
from contextlib import closing, contextmanager
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from app.core.config import settings


def key(value):
    if not re.fullmatch(r"uploads/[a-f0-9]{32}\.(pdf|docx|txt)", value):
        raise OSError("Invalid original key")
    return value


def verify(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise OSError("Original checksum mismatch")
    return data


class Disk:
    def path(self, name):
        path = settings.storage_dir / key(name)
        if path.is_symlink() or path.resolve().parent != settings.storage_dir.resolve() / "uploads":
            raise OSError("Unsafe original path")
        return path

    def read(self, name):
        return self.path(name).read_bytes()

    def create(self, name, data):
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Publish only complete files, without replacing an existing original.
        with TemporaryDirectory(dir=path.parent) as stage:
            temp = Path(stage) / "original"
            temp.write_bytes(data)
            path.hardlink_to(temp)

    def remove(self, name):
        self.path(name).unlink(missing_ok=True)


@lru_cache(maxsize=2)
def role_client(region):
    import boto3
    from botocore.config import Config

    session = boto3.Session(region_name=region)
    creds = session.get_credentials()
    if not creds or creds.method != "iam-role":
        raise OSError("EC2 instance role required")
    return session.client(
        "s3",
        config=Config(
            ignore_configured_endpoint_urls=True,
            connect_timeout=4,
            read_timeout=20,
            retries={"total_max_attempts": 3},
        ),
    )


class S3:
    def __init__(self):
        if not settings.s3_bucket or not settings.s3_region:
            raise OSError("Missing private bucket configuration")
        self.bucket = settings.s3_bucket

    def call(self, operation, name, **kwargs):
        try:
            client = role_client(settings.s3_region)
            return getattr(client, operation)(Bucket=self.bucket, Key=key(name), **kwargs)
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code")
            if code == "NoSuchKey":
                raise FileNotFoundError("Missing original") from None
            if code == "PreconditionFailed":
                raise FileExistsError("Original already exists") from None
            raise OSError("Private storage unavailable") from None

    def read(self, name):
        result = self.call("get_object", name)
        try:
            with closing(result["Body"]) as stream:
                data = stream.read(settings.max_upload_bytes + 1)
                if len(data) > settings.max_upload_bytes:
                    raise OSError()
                return data
        except Exception:
            raise OSError("Cannot read original") from None

    def create(self, name, data):
        checksum = base64.b64encode(hashlib.sha256(data).digest()).decode()
        self.call(
            "put_object",
            name,
            Body=data,
            ChecksumSHA256=checksum,
            IfNoneMatch="*",
            ServerSideEncryption="AES256",
        )

    def remove(self, name):
        self.call("delete_object", name)


def current():
    return S3() if settings.original_store == "s3" else Disk()


@contextmanager
def materialize(name, digest):
    store = current()
    if isinstance(store, Disk):
        yield store.path(name)
    else:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / Path(key(name)).name
            path.write_bytes(verify(store.read(name), digest))
            yield path
