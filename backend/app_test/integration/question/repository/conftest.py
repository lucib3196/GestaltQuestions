import pytest
from sqlmodel import Session

from backend.resources.models import Resource, ResourceType


@pytest.fixture
def question_resource(db_session: Session) -> Resource:
    """Stage the resource row backing a question without committing it."""
    resource = Resource(type=ResourceType.QUESTION)
    db_session.add(resource)
    db_session.flush()
    return resource
