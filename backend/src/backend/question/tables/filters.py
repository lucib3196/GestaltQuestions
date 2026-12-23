"""Build explicit question and relationship filter conditions."""

from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import col

from backend.collections.models import QuestionCollectionLink
from backend.question import (
    QType,
    Question,
    QuestionQTypeLink,
    QuestionTopicLink,
    QuestionType,
    Topic,
)
from backend.question.tables.schemas import QuestionSearchParamsBase
from backend.resources import Resource, ResourceStatus
from backend.runtime import RuntimeLanguage
from backend.runtime.models import QuestionRuntime


def question_conditions(params: QuestionSearchParamsBase) -> list[ColumnElement[bool]]:
    """Build common conditions against the question and resource models."""
    conditions: list[ColumnElement[bool]] = []
    question_id = col(Question.id)

    if params.question_id:
        conditions.append(question_id == params.question_id)
    if params.question_ids is not None:
        conditions.append(question_id.in_(params.question_ids))
    if params.search:
        conditions.append(col(Question.title).ilike(f"%{params.search}%"))
    if params.status:
        conditions.append(col(Resource.status) == ResourceStatus(params.status.value))
    if params.isAdaptive is not None:
        conditions.append(col(Question.isAdaptive) == params.isAdaptive)
    if params.ai_generated is not None:
        conditions.append(col(Question.ai_generated) == params.ai_generated)

    topic = params.topic.strip() if params.topic else None
    if topic:
        conditions.append(_topic_condition(question_id, topic))
    qtypes = _enum_values(params.qtype)
    if qtypes:
        conditions.append(_qtype_condition(question_id, qtypes))
    languages = _enum_values(params.language)
    if languages:
        conditions.append(_language_condition(question_id, languages))

    return conditions


def question_in_collection(collection_id: UUID) -> ColumnElement[bool]:
    """Require direct membership without duplicating question rows."""
    return (
        select(1)
        .select_from(QuestionCollectionLink)
        .where(
            col(QuestionCollectionLink.question_id) == col(Question.id),
            col(QuestionCollectionLink.collection_id) == collection_id,
        )
        .exists()
    )


def _topic_condition(question_id: ColumnElement, topic: str) -> ColumnElement[bool]:
    """Match a related topic without changing the displayed topic list."""
    return (
        select(1)
        .select_from(QuestionTopicLink)
        .join(Topic, col(Topic.id) == col(QuestionTopicLink.topic_id))
        .where(
            col(QuestionTopicLink.question_id) == question_id,
            col(Topic.name).ilike(f"%{topic}%"),
        )
        .exists()
    )


def _qtype_condition(
    question_id: ColumnElement, qtypes: list[QType]
) -> ColumnElement[bool]:
    """Match any selected related question type."""
    return (
        select(1)
        .select_from(QuestionQTypeLink)
        .join(QuestionType, col(QuestionType.id) == col(QuestionQTypeLink.qtype_id))
        .where(
            col(QuestionQTypeLink.question_id) == question_id,
            col(QuestionType.name).in_(qtypes),
        )
        .exists()
    )


def _language_condition(
    question_id: ColumnElement, languages: list[RuntimeLanguage]
) -> ColumnElement[bool]:
    """Match selected enabled runtimes without changing displayed languages."""
    return (
        select(1)
        .select_from(QuestionRuntime)
        .where(
            col(QuestionRuntime.question_id) == question_id,
            col(QuestionRuntime.enabled),
            col(QuestionRuntime.language).in_(languages),
        )
        .exists()
    )


def _enum_values[Value: StrEnum](value: Value | list[Value] | None) -> list[Value]:
    """Normalize single-value and multi-value filters."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]
