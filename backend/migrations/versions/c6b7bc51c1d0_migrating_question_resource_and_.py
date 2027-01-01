"""Move question metadata and access grants into the resource tables.

Revision ID: c6b7bc51c1d0
Revises: 6c4d091bd9e1
Create Date: 2026-11-30 16:28:29.540429

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c6b7bc51c1d0"
down_revision: str | Sequence[str] | None = "6c4d091bd9e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Move question metadata and direct grants into the resource tables."""
    op.execute(
        "LOCK TABLE question, question_access, resource, resource_access "
        "IN ACCESS EXCLUSIVE MODE"
    )
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM question_access AS qa
                JOIN question AS q ON q.id = qa.question_id
                WHERE qa.access_level = 'OWNER'
                  AND qa.developer_id IS DISTINCT FROM q.created_by_id
            ) THEN
                RAISE EXCEPTION
                    'A legacy OWNER grant conflicts with question.created_by_id';
            END IF;
        END;
        $$
    """)
    op.execute("""
        INSERT INTO resource (id, type, status, owner_id, created_at, updated_at)
        SELECT q.id, 'QUESTION', q.status::text::resource_status, q.created_by_id,
               COALESCE(q.created_at AT TIME ZONE 'UTC', CURRENT_TIMESTAMP),
               COALESCE(q.updated_at AT TIME ZONE 'UTC',
                        q.created_at AT TIME ZONE 'UTC', CURRENT_TIMESTAMP)
        FROM question AS q
    """)
    op.execute("""
        INSERT INTO resource_access (
            id, resource_id, granted_to_id, granted_by_id,
            access_level, created_at, updated_at
        )
        SELECT qa.id, qa.question_id, qa.developer_id, qa.granted_by_id,
               qa.access_level::text::resource_access_level,
               qa.created_at AT TIME ZONE 'UTC',
               qa.updated_at AT TIME ZONE 'UTC'
        FROM question_access AS qa
        WHERE qa.access_level <> 'OWNER'
    """)

    _replace_question_view(resource_backed=True)
    op.create_foreign_key(
        "fk_question_resource", "question", "resource", ["id"], ["id"]
    )
    op.drop_table("question_access")
    op.drop_index("ix_question_id", table_name="question")
    for column in ("created_by_id", "updated_at", "created_at", "status"):
        op.drop_column("question", column)


def downgrade() -> None:
    """Restore question metadata and direct grants to their legacy tables."""
    op.execute(
        "LOCK TABLE question, resource, resource_access IN ACCESS EXCLUSIVE MODE"
    )
    op.add_column(
        "question",
        sa.Column(
            "status",
            postgresql.ENUM(
                "ARCHIVED", "DRAFT", "PUBLISHED", name="status", create_type=False
            ),
            server_default=sa.text("'DRAFT'::status"),
            nullable=False,
        ),
    )
    op.add_column("question", sa.Column("created_at", postgresql.TIMESTAMP()))
    op.add_column("question", sa.Column("updated_at", postgresql.TIMESTAMP()))
    op.add_column("question", sa.Column("created_by_id", sa.UUID()))
    op.drop_constraint("fk_question_resource", "question", type_="foreignkey")
    op.create_foreign_key(
        op.f("question_created_by_id_fkey"),
        "question",
        "developer_profile",
        ["created_by_id"],
        ["id"],
    )
    op.create_index(op.f("ix_question_id"), "question", ["id"], unique=False)

    op.create_table(
        "question_access",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("question_id", sa.UUID(), nullable=False),
        sa.Column("developer_id", sa.UUID(), nullable=False),
        sa.Column(
            "access_level",
            postgresql.ENUM(
                "VIEW", "EDIT", "FULL", "OWNER", name="accesslevel", create_type=False
            ),
            nullable=False,
        ),
        sa.Column("created_at", postgresql.TIMESTAMP(), nullable=False),
        sa.Column("updated_at", postgresql.TIMESTAMP(), nullable=False),
        sa.Column("granted_by_id", sa.UUID()),
        sa.ForeignKeyConstraint(
            ["developer_id"],
            ["developer_profile.id"],
            name=op.f("question_access_developer_id_fkey"),
        ),
        sa.ForeignKeyConstraint(
            ["granted_by_id"],
            ["developer_profile.id"],
            name=op.f("question_access_granted_by_id_fkey"),
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["question.id"],
            name=op.f("question_access_question_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("question_access_pkey")),
        sa.UniqueConstraint(
            "question_id",
            "developer_id",
            name=op.f("uq_question_access_question_developer"),
        ),
    )
    op.create_index(
        op.f("uq_question_access_one_owner_per_question"),
        "question_access",
        ["question_id"],
        unique=True,
        postgresql_where=sa.text("access_level = 'OWNER'"),
    )
    op.create_index(
        op.f("ix_question_access_id"), "question_access", ["id"], unique=False
    )

    op.execute("""
        UPDATE question AS q
        SET created_by_id = r.owner_id,
            status = r.status::text::status,
            created_at = r.created_at AT TIME ZONE 'UTC',
            updated_at = r.updated_at AT TIME ZONE 'UTC'
        FROM resource AS r
        WHERE r.id = q.id AND r.type = 'QUESTION'
    """)
    op.execute("""
        INSERT INTO question_access (
            id, question_id, developer_id, granted_by_id,
            access_level, created_at, updated_at
        )
        SELECT ra.id, ra.resource_id, ra.granted_to_id, ra.granted_by_id,
               ra.access_level::text::accesslevel,
               ra.created_at AT TIME ZONE 'UTC',
               ra.updated_at AT TIME ZONE 'UTC'
        FROM resource_access AS ra
        JOIN question AS q ON q.id = ra.resource_id
    """)
    _replace_question_view(resource_backed=False)
    op.execute("""
        DELETE FROM resource AS r
        USING question AS q
        WHERE r.id = q.id AND r.type = 'QUESTION'
    """)


def _replace_question_view(*, resource_backed: bool) -> None:
    """Keep the legacy view shape while changing where it reads metadata."""
    if resource_backed:
        metadata_query = """
            SELECT id, owner_id, status::text::status AS status,
                   created_at AT TIME ZONE 'UTC' AS created_at,
                   updated_at AT TIME ZONE 'UTC' AS updated_at
            FROM resource
            WHERE type = 'QUESTION'
        """
    else:
        metadata_query = """
            SELECT id, created_by_id AS owner_id, status, created_at, updated_at
            FROM question
        """

    op.execute(f"""
        CREATE OR REPLACE VIEW question_table_view AS
        SELECT q.id AS question_id, dp.user_id, dp.id AS developer_profile_id,
               q.title, i.id AS institution_id, i.name AS institution,
               u.email AS created_by, q."isAdaptive", qm.status,
               array_agg(DISTINCT t.name::text ORDER BY t.name::text) AS topics,
               array_agg(DISTINCT qt.name::text ORDER BY qt.name::text)
                   AS question_type,
               COALESCE(
                   array_agg(DISTINCT qr.language::text ORDER BY qr.language::text)
                       FILTER (WHERE qr.language IS NOT NULL),
                   ARRAY[]::text[]
               ) AS available_runtimes,
               qm.created_at, qm.updated_at
        FROM question AS q
        JOIN ({metadata_query}) AS qm ON qm.id = q.id
        JOIN developer_profile AS dp ON dp.id = qm.owner_id
        JOIN "user" AS u ON u.id = dp.user_id
        LEFT JOIN institution AS i ON i.id = u.institution_id
        LEFT JOIN question_topic_link AS tl ON tl.question_id = q.id
        LEFT JOIN topic AS t ON t.id = tl.topic_id
        LEFT JOIN question_qtype_link AS qtl ON qtl.question_id = q.id
        LEFT JOIN question_type AS qt ON qt.id = qtl.qtype_id
        LEFT JOIN question_runtime AS qr ON qr.question_id = q.id
        GROUP BY q.id, dp.id, u.id, i.id, qm.status, qm.created_at, qm.updated_at
    """)
