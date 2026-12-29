from sqlalchemy import String, cast, func, select
from sqlalchemy.sql import ColumnElement, Select
from sqlmodel import col

from backend.question.models import (
    Question,
    QuestionQTypeLink,
    QuestionTopicLink,
    QuestionType,
    Topic,
)
from backend.resources import Resource, ResourceType
from backend.runtime.models import QuestionRuntime


def aggregate_values(value: ColumnElement, dialect: str) -> ColumnElement:
    """Return metadata values in the database's supported list format."""
    text_value = cast(value, String)
    if dialect == "sqlite":
        return func.json_group_array(text_value)
    if dialect == "postgresql":
        return func.array_agg(text_value)
    raise ValueError(f"Unsupported question table dialect: {dialect}")


def question_rows_statement(dialect: str) -> Select:
    """Select question fields and metadata, with one row per question."""
    question_id = col(Question.id)

    # Related metadata: each expression returns one list per question.
    topics = (
        select(aggregate_values(col(Topic.name), dialect))  # type: ignore
        .select_from(QuestionTopicLink)
        .join(Topic, col(Topic.id) == col(QuestionTopicLink.topic_id))
        .where(col(QuestionTopicLink.question_id) == question_id)
        .scalar_subquery()
    )
    question_types = (
        select(aggregate_values(col(QuestionType.name), dialect))  # type: ignore
        .select_from(QuestionQTypeLink)
        .join(QuestionType, col(QuestionType.id) == col(QuestionQTypeLink.qtype_id))
        .where(col(QuestionQTypeLink.question_id) == question_id)
        .scalar_subquery()
    )
    languages = (
        select(aggregate_values(col(QuestionRuntime.language), dialect))  # type: ignore
        .where(
            col(QuestionRuntime.question_id) == question_id,
            col(QuestionRuntime.enabled),
        )
        .scalar_subquery()
    )
    # Central definition of the fields returned by the base query.
    return (
        select(
            question_id.label("question_id"),
            col(Question.title),
            col(Question.isAdaptive),
            col(Question.ai_generated),
            col(Resource.owner_id),
            col(Resource.status),
            col(Resource.created_at),
            col(Resource.updated_at),
            topics.label("topics"),
            question_types.label("question_type"),
            languages.label("available_runtimes"),
        )
        .select_from(Question)
        .join(Resource, col(Resource.id) == question_id)
        .where(col(Resource.type) == ResourceType.QUESTION)
    )
