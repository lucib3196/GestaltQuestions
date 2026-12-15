from typing import Protocol
from uuid import UUID


class Actor(Protocol):
    @property
    def id(self) -> UUID: ...


class ResourceSubtype(Protocol):
    @property
    def id(self) -> UUID: ...

    id = None
