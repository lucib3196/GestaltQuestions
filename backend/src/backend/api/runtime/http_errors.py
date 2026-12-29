"""Translate runtime and persistence failures into HTTP responses."""

from collections.abc import Generator
from contextlib import contextmanager

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from backend.core import logger
from backend.question.exceptions import QuestionDBError, QuestionNotFound
from backend.question.storage.exceptions import QuestionStorageException
from backend.runtime.exceptions import (
    MissingQuestionFileError,
    QuestionRuntimeDBError,
    RuntimePrepareError,
)


@contextmanager
def runtime_http_errors() -> Generator[None]:
    """Expose configuration errors while keeping internal failures in logs."""
    try:
        yield
    except QuestionNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (RuntimePrepareError, MissingQuestionFileError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except IntegrityError as exc:
        logger.exception("Runtime configuration persistence conflict")
        raise HTTPException(
            status_code=409, detail="Runtime configurations conflict with stored data."
        ) from exc
    except (
        QuestionRuntimeDBError,
        QuestionDBError,
        QuestionStorageException,
        SQLAlchemyError,
    ) as exc:
        logger.exception("Runtime operation failed")
        raise HTTPException(
            status_code=500, detail="Runtime operation failed."
        ) from exc
