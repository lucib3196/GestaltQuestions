from typing import Protocol
from uuid import UUID


class Actor(Protocol):
    @property
    def id(self) -> UUID: ...