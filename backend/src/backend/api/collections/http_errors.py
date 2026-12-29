from collections.abc import Generator
from contextlib import contextmanager

from fastapi import HTTPException

from backend.collections.exceptions import (
    QuestionAlreadyInCollectionError,
    QuestionCollectionError,
    QuestionCollectionNotFoundError,
)
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound


@contextmanager
def collection_http_errors() -> Generator[None]:
    """Translate collection manager errors into HTTP responses."""
    try:
        yield
    except (ResourceNotFound, QuestionCollectionNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except QuestionAlreadyInCollectionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except QuestionCollectionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
