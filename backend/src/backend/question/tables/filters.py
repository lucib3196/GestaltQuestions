from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import Subquery
from sqlmodel import col

from backend.question import QuestionQTypeLink, QuestionTopicLink, QuestionType, Topic
from backend.question_runtime.model import QuestionRunTime
from backend.resources.models import ResourceStatus
from backend.tables import FilterBuilder

from .schemas import PublishedQuestionSearch, QuestionSearchParamsBase


class QuestionTableFilterBuilder[QuestionParams: QuestionSearchParamsBase](
    FilterBuilder[QuestionParams]
):
    """Build filters that apply to all question table lists."""

    def build(self, subquery: Subquery) -> list[ColumnElement[bool]]:
        """Apply all supplied common grid filters."""
        self.add_question_id(subquery)
        self.add_question_ids(subquery)
        self.add_title(subquery)
        self.add_status(subquery)
        self.add_topic(subquery)
        self.add_is_adaptive(subquery)
        self.add_ai_generated(subquery)
        self.add_qtype(subquery)
        self.add_language(subquery)
        return self.filters

    def add_question_id(self, subquery: Subquery) -> None:
        """Match one question ID."""
        if not self.params.question_id:
            return

        self.filters.append(subquery.c.question_id == self.params.question_id)

    def add_question_ids(self, subquery: Subquery) -> None:
        """Match the supplied set of question IDs."""
        if self.params.question_ids is None:
            return

        self.filters.append(subquery.c.question_id.in_(self.params.question_ids))

    def add_title(self, subquery: Subquery) -> None:
        """Match a question title substring."""
        if not self.params.search:
            return

        self.filters.append(subquery.c.title.ilike(f"%{self.params.search}%"))

    def add_status(self, subquery: Subquery) -> None:
        """Match the resource lifecycle status."""
        if not self.params.status:
            return

        self.filters.append(
            subquery.c.status == ResourceStatus(self.params.status.value)
        )

    def add_topic(self, subquery: Subquery) -> None:
        """Match a topic name substring."""
        topic = self.params.topic.strip() if self.params.topic else None
        if not topic:
            return

        topic_match = (
            select(1)
            .select_from(QuestionTopicLink)
            .join(Topic, col(Topic.id) == col(QuestionTopicLink.topic_id))
            .where(col(QuestionTopicLink.question_id) == subquery.c.question_id)
            .where(col(Topic.name).ilike(f"%{topic}%"))
            .exists()
        )

        self.filters.append(topic_match)

    def add_is_adaptive(self, subquery: Subquery) -> None:
        """Match the adaptive flag."""
        if self.params.isAdaptive is None:
            return

        self.filters.append(subquery.c.isAdaptive == self.params.isAdaptive)

    def add_ai_generated(self, subquery: Subquery) -> None:
        """Match the AI generation flag."""
        if self.params.ai_generated is None:
            return

        self.filters.append(subquery.c.ai_generated == self.params.ai_generated)

    def add_qtype(self, subquery: Subquery) -> None:
        """Match any selected question type."""
        qtypes = self._enum_values(self.params.qtype)
        if not qtypes:
            return

        qtype_match = (
            select(1)
            .select_from(QuestionQTypeLink)
            .join(
                QuestionType,
                col(QuestionType.id) == col(QuestionQTypeLink.qtype_id),
            )
            .where(col(QuestionQTypeLink.question_id) == subquery.c.question_id)
            .where(col(QuestionType.name).in_(qtypes))
            .exists()
        )

        self.filters.append(qtype_match)

    def add_language(self, subquery: Subquery) -> None:
        """Match any selected enabled runtime language."""
        languages = self._enum_values(self.params.language)
        if not languages:
            return

        runtime_match = (
            select(1)
            .select_from(QuestionRunTime)
            .where(col(QuestionRunTime.question_id) == subquery.c.question_id)
            .where(col(QuestionRunTime.enabled))
            .where(col(QuestionRunTime.language).in_(languages))
            .exists()
        )

        self.filters.append(runtime_match)

    @staticmethod
    def _enum_values[Value: StrEnum](value: Value | list[Value] | None) -> list[Value]:
        """Normalize single-value and multi-value filters."""
        if value is None:
            return []
        return value if isinstance(value, list) else [value]


class PublishedQuestionFilterBuilder(
    QuestionTableFilterBuilder[PublishedQuestionSearch]
):
    """Add creator details to the common question filters."""

    def build(self, subquery: Subquery) -> list[ColumnElement[bool]]:
        """Apply the published-list institution and creator email filters."""
        super().build(subquery)
        if self.params.institution is not None:
            self.filters.append(subquery.c.institution == self.params.institution)

        email = (self.params.created_by_email or "").strip()
        if email:
            self.filters.append(subquery.c.created_by_email.ilike(f"%{email}%"))
        return self.filters
