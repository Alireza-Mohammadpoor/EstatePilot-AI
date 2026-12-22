"""Storage abstraction for property media. Only local disk is implemented."""

import uuid
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class StorageBackend(Protocol):
    def save(self, data: bytes, suffix: str) -> str: ...
    def path(self, key: str) -> Path: ...


class LocalStorage:
    def __init__(self, root: str | None = None):
        self.root = Path(root or get_settings().media_root).resolve()

    def save(self, data: bytes, suffix: str) -> str:
        if not suffix.startswith(".") or not suffix[1:].isalnum():
            raise ValueError("Invalid file suffix")
        key = f"{uuid.uuid4().hex}{suffix.lower()}"
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / key).write_bytes(data)
        return key

    def path(self, key: str) -> Path:
        resolved = (self.root / key).resolve()
        if not resolved.is_relative_to(self.root):
            raise ValueError("Path traversal blocked")
        return resolved
