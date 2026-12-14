from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from app.core.config import get_settings


class StorageNotConfiguredError(RuntimeError):
    """Raised when cloud object storage is selected without required credentials."""


@dataclass(frozen=True)
class StoredObject:
    provider: str
    bucket: str | None
    path: str


class StorageProvider(ABC):
    """Abstract object storage interface decoupled from Neon PostgreSQL."""

    provider_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if this provider has all required settings."""

    @abstractmethod
    def put_object(self, organization_id: UUID, object_key: str, data: bytes, mime_type: str) -> StoredObject:
        """Persist raw document bytes privately scoped under organization_id."""

    @abstractmethod
    def get_object(self, path: str) -> bytes:
        """Read document bytes by storage path."""

    @abstractmethod
    def delete_object(self, path: str) -> None:
        """Delete document bytes if present."""


class LocalDevStorageProvider(StorageProvider):
    """Development-only local filesystem adapter (not for long-term production uploads)."""

    provider_name = "local_dev"

    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir).resolve()

    def is_configured(self) -> bool:
        return True

    def _resolve_safe(self, relative_key: str) -> Path:
        target = (self.base_dir / relative_key).resolve()
        if self.base_dir not in target.parents and target != self.base_dir:
            raise ValueError("Path traversal detected in storage key.")
        return target

    def put_object(self, organization_id: UUID, object_key: str, data: bytes, mime_type: str) -> StoredObject:
        rel_key = f"{organization_id}/{object_key}"
        target = self._resolve_safe(rel_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return StoredObject(provider=self.provider_name, bucket=None, path=rel_key)

    def get_object(self, path: str) -> bytes:
        target = self._resolve_safe(path)
        return target.read_bytes()

    def delete_object(self, path: str) -> None:
        target = self._resolve_safe(path)
        if target.exists():
            target.unlink()


class S3CompatibleStorageProvider(StorageProvider):
    """S3/Cloudflare R2 compatible storage provider (requires cloud credentials)."""

    provider_name = "s3_compatible"

    def __init__(
        self,
        endpoint_url: str,
        bucket: str,
        region: str,
        access_key_id: str,
        secret_access_key: str,
    ) -> None:
        self.endpoint_url = endpoint_url.strip()
        self.bucket = bucket.strip()
        self.region = region.strip() or "auto"
        self.access_key_id = access_key_id.strip()
        self.secret_access_key = secret_access_key.strip()

    def is_configured(self) -> bool:
        return bool(self.bucket and self.access_key_id and self.secret_access_key)

    def _require_ready(self) -> None:
        if not self.is_configured():
            raise StorageNotConfiguredError(
                "Cloud Object Storage (S3/R2) is not configured. Missing bucket or credentials."
            )

    def put_object(self, organization_id: UUID, object_key: str, data: bytes, mime_type: str) -> StoredObject:
        self._require_ready()
        raise StorageNotConfiguredError("S3 client runtime (boto3) is not installed in this environment.")

    def get_object(self, path: str) -> bytes:
        self._require_ready()
        raise StorageNotConfiguredError("S3 client runtime (boto3) is not installed in this environment.")

    def delete_object(self, path: str) -> None:
        self._require_ready()
        raise StorageNotConfiguredError("S3 client runtime (boto3) is not installed in this environment.")


def get_storage_provider() -> StorageProvider:
    settings = get_settings()
    if settings.storage_provider.lower() in {"s3", "r2", "s3_compatible"}:
        return S3CompatibleStorageProvider(
            endpoint_url=settings.s3_endpoint_url,
            bucket=settings.s3_bucket,
            region=settings.s3_region,
            access_key_id=settings.s3_access_key_id,
            secret_access_key=settings.s3_secret_access_key,
        )
    if settings.env_name == "production":
        raise StorageNotConfiguredError("Local storage is disabled in production; configure S3/R2.")
    return LocalDevStorageProvider(settings.storage_local_dir)
