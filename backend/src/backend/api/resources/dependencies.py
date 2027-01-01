from typing import Annotated

from fastapi import Depends

from backend.api.dependencies import SessionDep
from backend.developer.model import DeveloperProfile
from backend.resources import ResourceGrantManager
from backend.resources.repository import ResourceAccessRepository, ResourceRepository


def get_resource_repository(session: SessionDep) -> ResourceRepository:
    """Build the resource repository for this request."""
    return ResourceRepository(session)


def get_resource_access_repository(session: SessionDep) -> ResourceAccessRepository:
    """Read direct grants in the request's database session."""
    return ResourceAccessRepository(session)


ResourceRepoDep = Annotated[ResourceRepository, Depends(get_resource_repository)]
ResourceAccessRepoDep = Annotated[
    ResourceAccessRepository, Depends(get_resource_access_repository)
]


def get_resource_grants(
    session: SessionDep, grants: ResourceAccessRepoDep
) -> ResourceGrantManager[DeveloperProfile]:
    """Build the grant manager with the request's grant repository."""
    return ResourceGrantManager(session, grants)


ResourceGrantsDep = Annotated[
    ResourceGrantManager[DeveloperProfile], Depends(get_resource_grants)
]


def begin_access_snapshot(session: SessionDep) -> None:
    """Start a consistent read before actor lookup uses the request session."""
    connection = session.connection()
    if connection.dialect.name == "postgresql":
        connection.exec_driver_sql(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
        )
    elif (
        connection.dialect.name == "sqlite"
        and not connection.connection.driver_connection.in_transaction  # type: ignore
    ):
        # SQLite's legacy driver does not begin transactions for SELECT.
        connection.exec_driver_sql("BEGIN")
