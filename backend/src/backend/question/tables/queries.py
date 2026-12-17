from collections.abc import Callable, Sequence
from functools import partial
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import ColumnElement, Select, Subquery
from sqlmodel import Session, col

from backend.accounts.model import Institution, User
from backend.collections.models import QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.question.resolvers.visibility import QuestionVisibility
from backend.resources import ResourceAccess, ResourceStatus
from backend.tables import FilterBuilder, Table, TableExtension, TableQueryComposer

from .filters import PublishedQuestionFilterBuilder, QuestionTableFilterBuilder
from .projection import aggregate_values, question_projection
from .schemas import (
    PublishedQuestionRow,
    PublishedQuestionSearch,
    QuestionSearchParams,
    QuestionSearchParamsBase,
    QuestionTableRowBase,
    SharedByMeQuestionTableRow,
    SharedWithMeQuestionTableRow,
)

QuestionScope = Callable[[Select, Subquery], Select]


class QuestionListExtension(TableExtension):
    """Apply a list's scope and metadata to the shared projection."""

    def __init__(self, scope: QuestionScope) -> None:
        """Bind the list scope to the generic table extension."""
        self._scope = scope

    def apply(self, stmt: Select, subquery: Subquery) -> Select:
        """Apply the configured list scope."""
        return self._scope(stmt, subquery)


class QuestionQueryComposer[Params: QuestionSearchParamsBase](
    TableQueryComposer[Params]
):
    """Compose question searches with stable ordering and shared metadata."""

    def build_base_subquery(self, table_name: str = "question_rows") -> Subquery:
        """Build the question projection in the session's SQL dialect."""
        return question_projection(self.dialect, table_name)

    def apply_ordering(self, stmt: Select, _params: Params, table: Subquery) -> Select:
        """Sort newest updates first with a stable tie-breaker for pagination."""
        return stmt.order_by(
            table.c.updated_at.desc().nulls_last(),
            table.c.created_at.desc(),
            table.c.question_id,
        )


class QuestionTables:
    """Search the question grids using a shared row projection."""

    def __init__(self, session: Session) -> None:
        """Bind table searches to a database session."""
        self._session = session
        self._dialect = session.get_bind().dialect.name

    def owned(
        self, owner_id: UUID, params: QuestionSearchParams | None = None
    ) -> Sequence[QuestionTableRowBase]:
        """Search questions owned by the developer, optionally in a collection."""
        params = params or QuestionSearchParams()
        return self._search(
            QuestionTableRowBase,
            params,
            QuestionTableFilterBuilder,
            partial(
                owned_questions, owner_id=owner_id, collection_id=params.collection_id
            ),
        )

    def published(
        self, params: PublishedQuestionSearch | None = None
    ) -> Sequence[PublishedQuestionRow]:
        """Search published questions across all owners."""
        return self._search(
            PublishedQuestionRow,
            params or PublishedQuestionSearch(),
            PublishedQuestionFilterBuilder,
            published_questions,
        )

    def shared_by_me(
        self, actor_id: UUID, params: QuestionSearchParams | None = None
    ) -> Sequence[SharedByMeQuestionTableRow]:
        """Search questions the developer shared and can still view."""
        return self._search(
            SharedByMeQuestionTableRow,
            params or QuestionSearchParams(),
            QuestionTableFilterBuilder,
            partial(
                shared_questions,
                matches=and_(
                    col(ResourceAccess.granted_by_id) == actor_id,
                    col(ResourceAccess.resource_id).in_(
                        QuestionVisibility.visible_ids(actor_id)
                    ),
                ),
                dialect=self._dialect,
            ),
        )

    def shared_with_me(
        self, actor_id: UUID, params: QuestionSearchParams | None = None
    ) -> Sequence[SharedWithMeQuestionTableRow]:
        """Search questions with a direct grant made to the developer."""
        return self._search(
            SharedWithMeQuestionTableRow,
            params or QuestionSearchParams(),
            QuestionTableFilterBuilder,
            partial(
                shared_questions,
                matches=col(ResourceAccess.granted_to_id) == actor_id,
                dialect=self._dialect,
            ),
        )

    def in_collection(
        self,
        collection_id: UUID,
        actor_id: UUID | None,
        params: QuestionSearchParams | None = None,
    ) -> Sequence[QuestionTableRowBase]:
        """Search visible questions after the caller checks collection access."""
        return self._search(
            QuestionTableRowBase,
            params or QuestionSearchParams(),
            QuestionTableFilterBuilder,
            lambda stmt, rows: stmt.where(
                collection_membership(rows, collection_id),
                rows.c.question_id.in_(QuestionVisibility.visible_ids(actor_id)),
            ),
        )

    def _search[Row: QuestionTableRowBase, Params: QuestionSearchParamsBase](
        self,
        row_model: type[Row],
        params: Params,
        filter_builder: type[FilterBuilder[Params]],
        scope: QuestionScope,
    ) -> Sequence[Row]:
        """Compose and execute a list search with the shared table machinery."""
        composer = QuestionQueryComposer(
            search_params_model=type(params),
            filter_builder=filter_builder,
            extensions=[QuestionListExtension(scope)],
            dialect_name=self._dialect,
        )
        return Table(self._session, row_model, composer).search(params)


def collection_membership(rows: Subquery, collection_id: UUID) -> ColumnElement[bool]:
    """Match questions directly linked to a collection."""
    return (
        select(1)
        .where(
            col(QuestionCollectionLink.question_id) == rows.c.question_id,
            col(QuestionCollectionLink.collection_id) == collection_id,
        )
        .exists()
    )


def owned_questions(
    stmt: Select, rows: Subquery, *, owner_id: UUID, collection_id: UUID | None
) -> Select:
    """Limit the list to questions owned by the developer."""
    stmt = stmt.where(rows.c.owner_id == owner_id)
    if collection_id is not None:
        stmt = stmt.where(collection_membership(rows, collection_id))
    return stmt


def published_questions(stmt: Select, rows: Subquery) -> Select:
    """Select published questions and attach available creator metadata."""
    return (
        stmt.where(rows.c.status == ResourceStatus.PUBLISHED)
        .outerjoin(DeveloperProfile, col(DeveloperProfile.id) == rows.c.owner_id)
        .outerjoin(User, col(User.id) == col(DeveloperProfile.user_id))
        .outerjoin(Institution, col(Institution.id) == col(User.institution_id))
        .add_columns(
            col(User.email).label("created_by_email"),
            col(User.id).label("user_id"),
            col(Institution.name).label("institution"),
        )
    )


def shared_questions(
    stmt: Select, rows: Subquery, *, matches: ColumnElement[bool], dialect: str
) -> Select:
    """Join one share summary per question for the matching grant direction."""
    grantor_profile = aliased(DeveloperProfile)
    recipient_profile = aliased(DeveloperProfile)
    grantor = aliased(User)
    recipient = aliased(User)
    resource_id = col(ResourceAccess.resource_id)

    summary = (
        select(
            resource_id,
            aggregate_values(col(recipient.id), dialect).label("member_ids"),
            aggregate_values(col(recipient.email), dialect).label("granted_to_emails"),
            aggregate_values(col(ResourceAccess.access_level), dialect).label(
                "access_levels"
            ),
            func.min(col(ResourceAccess.created_at)).label("shared_at"),
            func.min(col(grantor.email)).label("granted_by_email"),
        )
        .select_from(ResourceAccess)
        .outerjoin(grantor_profile, grantor_profile.id == ResourceAccess.granted_by_id)
        .outerjoin(grantor, grantor.id == grantor_profile.user_id)
        .join(recipient_profile, recipient_profile.id == ResourceAccess.granted_to_id)
        .join(recipient, recipient.id == recipient_profile.user_id)
        .where(matches)
        .group_by(resource_id)
        .subquery("share_summary")
    )
    return stmt.join(summary, summary.c.resource_id == rows.c.question_id).add_columns(
        summary.c.member_ids,
        summary.c.granted_to_emails,
        summary.c.access_levels,
        summary.c.shared_at,
        summary.c.granted_by_email,
    )
