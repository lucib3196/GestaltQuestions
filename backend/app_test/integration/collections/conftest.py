from __future__ import annotations

from typing import Any, Protocol

import pytest

from backend.collections.manager.authorization import CollectionAuthorizer
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import Collection
from backend.collections.repository.collections import CollectionRepository
from backend.resources.access.access import AccessManager
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)


@pytest.fixture
def collection_repo(db_session) -> CollectionRepository:
    return CollectionRepository(db_session)


@pytest.fixture
def resources(db_session) -> ResourceRepository:
    return ResourceRepository(db_session)


@pytest.fixture
def access(db_session) -> AccessManager:
    return AccessManager(db_session, ResourceAccessRepository(db_session))


@pytest.fixture
def collection_manager(
    db_session, collection_repo, resources, access
) -> CollectionManager:
    resources = ResourceRepository(db_session)
    return CollectionManager(
        session=db_session,
        repository=collection_repo,
        resources=resources,
        authorizer=CollectionAuthorizer(resources, access),
    )


class MakeCollection(Protocol):
    def __call__(self, **overrides: Any) -> Collection: ...


@pytest.fixture
def make_collection(db_session) -> MakeCollection:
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
