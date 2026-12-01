from collections.abc import Sequence
from typing import Literal, TypeVar

from sqlalchemy import String, cast, func, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.sql import Select
from sqlalchemy.sql.elements import Label
from sqlalchemy.sql.selectable import Subquery
from sqlmodel import SQLModel, col

from backend.question import (
    Question,
    QuestionQTypeLink,
    QuestionTopicLink,
    QuestionType,
    Topic,
)
from backend.question.views.schema import QuestionSearchParamsBase
from backend.question_runtime.model import QuestionRunTime
from backend.tables import FilterBuilder, TableExtension, TableQueryComposer

from .question_table_filters import QuestionTableFilterBuilder

QuestionParams = TypeVar("QuestionParams", bound=QuestionSearchParamsBase)


class QuestionTableQueryComposer[QuestionParams: QuestionSearchParamsBase](
    TableQueryComposer[QuestionParams]
):
    """Builds question table SQL statements without executing them."""

    def __init__(
        self,
        extensions: Sequence[TableExtension] | None = None,
        *,
        dialect_name: str,
        search_model: type[QuestionParams],
        filter_builder: type[
            FilterBuilder[QuestionParams]
        ] = QuestionTableFilterBuilder,
    ) -> None:
        super().__init__(
            search_params_model=search_model,
            filter_builder=filter_builder,
            extensions=extensions,
            dialect_name=dialect_name,
        )

    def build_base_subquery(self, table_name: str = "question_table") -> Subquery:
        """Build the reusable base question table subquery."""
        topics = self._cast_to_array(
            Topic,
            lookup_field="name",
            label="topics",
            dialect=self._dialect_name,
        )

        question_type = self._cast_to_array(
            QuestionType,
            lookup_field="name",
            label="question_type",
            dialect=self._dialect_name,
        )

        available_runtimes = self._cast_to_array(
            QuestionRunTime,
            lookup_field="language",
            label="available_runtimes",
            dialect=self._dialect_name,
        )

        stmt = (
            select(
                col(Question.id).label("question_id"),
                col(Question.title),
                col(Question.isAdaptive),
                col(Question.ai_generated),
                col(Question.status),
                col(Question.created_at),
                col(Question.created_by_id),
                col(Question.updated_at),
                topics,
                question_type,
                available_runtimes,
            )
            .outerjoin(
                QuestionTopicLink,
                col(Question.id) == col(QuestionTopicLink.question_id),
            )
            .outerjoin(Topic, col(Topic.id) == col(QuestionTopicLink.topic_id))
            .outerjoin(
                QuestionQTypeLink,
                col(Question.id) == col(QuestionQTypeLink.question_id),
            )
            .outerjoin(
                QuestionType,
                col(QuestionType.id) == col(QuestionQTypeLink.qtype_id),
            )
            .outerjoin(
                QuestionRunTime,
                (col(QuestionRunTime.question_id) == col(Question.id))
                & col(QuestionRunTime.enabled),
            )
            .group_by(
                col(Question.id),
                col(Question.title),
                col(Question.isAdaptive),
                col(Question.ai_generated),
                col(Question.status),
                col(Question.created_at),
                col(Question.created_by_id),
                col(Question.updated_at),
            )
        )
        return stmt.subquery(table_name)

    def apply_ordering(
        self, stmt: Select, params: QuestionParams, table: Subquery
    ) -> Select:
        return stmt.order_by(
            table.c.updated_at.desc().nulls_last(),
            table.c.created_at.desc(),
        )

    def _cast_to_array(
        self,
        model: type[SQLModel],
        *,
        lookup_field: str,
        label: str,
        dialect: Literal["sqlite", "postgresql"] | str,
    ) -> Label:
        try:
            field = getattr(model, lookup_field)
        except AttributeError as exc:
            raise ValueError(f"Cannot determine lookup field: {lookup_field}") from exc

        if dialect == "postgresql":
            return cast(
                func.array_agg(func.distinct(field)).filter(field.is_not(None)),
                ARRAY(String),
            ).label(label)

        if dialect == "sqlite":
            return (
                func.json_group_array(func.distinct(field))
                .filter(field.is_not(None))
                .label(label)
            )

        raise ValueError(f"Unsupported dialect: {dialect}")
