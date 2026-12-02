from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

import pytest
from sqlmodel import Session

if TYPE_CHECKING:
    from backend.collections.models import Collection


class MakeCollection(Protocol):
    def __call__(self, **overrides: Any) -> Collection: ...


@pytest.fixture
def make_collection(db_session: Session) -> MakeCollection:
    from backend.collections.models import Collection

    def make(**overrides: Any) -> Collection:
        collection = Collection(
            title=overrides.pop("title", "Collection"),
            **overrides,
        )
        db_session.add(collection)
        db_session.commit()
        db_session.refresh(collection)
        return collection

    return make
