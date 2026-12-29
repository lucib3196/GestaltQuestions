"""Sandbox requests, prepared question snapshots and rendered results."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from backend.question.models import QuestionRead
from backend.question_attempt.schema import QuizData
from backend.storage import FilePayload
from backend.utils import normalize_content

from .configuration import RuntimeEntryPoint
from .exceptions import MissingQuestionFileError


class RuntimeExecutionPayload(RuntimeEntryPoint):
    """Combine a selected entry point with files sent to the sandbox."""

    files: dict[str, str] = Field(default_factory=dict)


class QuestionFiles(BaseModel):
    """Collect question templates and the normalized execution file map."""

    question_html: str
    solution_html: str | None = None
    files: dict[str, str]

    @classmethod
    def from_file_data(
        cls,
        question_files: list[FilePayload],
    ) -> QuestionFiles:
        """Build the question file map and require its question template."""
        files = {
            file.filename: normalize_content(file.content) for file in question_files
        }

        if "question.html" not in files:
            raise MissingQuestionFileError("Question must include question.html")

        return cls(
            question_html=files["question.html"],
            solution_html=files.get("solution.html"),
            files=files,
        )


class PreparedQuestionBase(BaseModel):
    """Carry the metadata and files needed for execution."""

    qmeta: QuestionRead
    question_files: QuestionFiles


class PreparedStaticQuestion(PreparedQuestionBase):
    """Represent a question ready for static rendering."""

    kind: Literal["static"] = "static"


class PreparedAdaptiveQuestion(PreparedQuestionBase):
    """Represent a question with a selected executable runtime."""

    kind: Literal["adaptive"] = "adaptive"
    runtime: RuntimeExecutionPayload


PreparedQuestion = Annotated[
    PreparedStaticQuestion | PreparedAdaptiveQuestion,
    Field(discriminator="kind"),
]


class RenderedQuestion(BaseModel):
    """Return a generated question variant for browser rendering."""

    instance: UUID = Field(default_factory=uuid4)
    qmeta: QuestionRead
    question_html: str
    solution_html: str | None = None
    logs: list[str] = Field(default_factory=list)
    quiz_data: QuizData | dict[str, Any] | None = None
