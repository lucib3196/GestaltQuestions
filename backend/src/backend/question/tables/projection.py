from sqlalchemy import String, cast, func, select
from sqlalchemy.sql import ColumnElement, Subquery
from sqlmodel import col

from backend.question.models import (
    Question,
    QuestionQTypeLink,
    QuestionTopicLink,
    QuestionType,
    Topic,
)
from backend.question_runtime.model import QuestionRunTime
from backend.resources.models import Resource, ResourceType


def aggregate_values(value: ColumnElement, dialect: str) -> ColumnElement:
    """Return metadata values in the database's supported list format."""
    text_value = cast(value, String)
    if dialect == "sqlite":
        return func.json_group_array(text_value)
    if dialect == "postgresql":
        return func.array_agg(text_value)
    raise ValueError(f"Unsupported question table dialect: {dialect}")


def question_projection(dialect: str, table_name: str = "question_rows") -> Subquery:
    """Return one row per question resource with its grid metadata."""
    question_id = col(Question.id)
    topics = (
        select(aggregate_values(col(Topic.name), dialect))
        .select_from(QuestionTopicLink)
        .join(Topic, col(Topic.id) == col(QuestionTopicLink.topic_id))
        .where(col(QuestionTopicLink.question_id) == question_id)
        .scalar_subquery()
    )
    question_types = (
        select(aggregate_values(col(QuestionType.name), dialect))
        .select_from(QuestionQTypeLink)
        .join(QuestionType, col(QuestionType.id) == col(QuestionQTypeLink.qtype_id))
        .where(col(QuestionQTypeLink.question_id) == question_id)
        .scalar_subquery()
    )
    runtimes = (
        select(aggregate_values(col(QuestionRunTime.language), dialect))
        .where(
            col(QuestionRunTime.question_id) == question_id,
            col(QuestionRunTime.enabled),
        )
        .scalar_subquery()
    )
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
            runtimes.label("available_runtimes"),
        )
        .select_from(Question)
        .join(Resource, col(Resource.id) == question_id)
        .where(col(Resource.type) == ResourceType.QUESTION)
        .subquery(table_name)
    )
