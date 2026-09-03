"""Object storage provider interface and in-memory mock."""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, ConfigDict

from app.core.config import get_settings


class StoredObject(BaseModel):
    """Stored object metadata."""

    model_config = ConfigDict(extra="forbid")

    key: str
    size_bytes: int
    content_type: str


class ObjectStorageProvider(ABC):
    """Abstract object storage provider."""

    @abstractmethod
    async def put_object(
        self,
        *,
        key: str,
        data: bytes,
        content_type: str,
    ) -> StoredObject:
        """Store an object."""

    @abstractmethod
    async def get_object(self, *, key: str) -> bytes:
        """Retrieve an object by key."""


class MockObjectStorageProvider(ObjectStorageProvider):
    """In-memory object storage for tests and local dev."""

    provider_name = "mock"

    def __init__(self) -> None:
        self._objects: dict[str, tuple[bytes, str]] = {}

    async def put_object(self, *, key: str, data: bytes, content_type: str) -> StoredObject:
        self._objects[key] = (data, content_type)
        return StoredObject(key=key, size_bytes=len(data), content_type=content_type)

    async def get_object(self, *, key: str) -> bytes:
        if key not in self._objects:
            raise FileNotFoundError(key)
        data, _ = self._objects[key]
        return data


_mock_storage = MockObjectStorageProvider()


def get_object_storage_provider() -> ObjectStorageProvider:
    """Return configured object storage provider."""
    _ = get_settings()
    return _mock_storage
