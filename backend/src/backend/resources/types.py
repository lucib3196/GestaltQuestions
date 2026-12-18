from typing import Protocol
from uuid import UUID


class Actor(Protocol):
    @property
    def id(self) -> UUID: ...


class ResourceSubtype(Protocol):
    @property
    def id(self) -> UUID: ...


class ResourceUpdate(Protocol):
    """Describe the shared fields available during resource updates."""

    @property
    def status(self) -> str | None:
        """Return the requested resource status, or None to keep it unchanged."""
        ...
