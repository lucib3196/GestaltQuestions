"""Move collection metadata and access grants into the resource tables.

Revision ID: e2b090673a78
Revises: c6b7bc51c1d0
Create Date: 2026-12-01 13:47:18.979068

"""

from collections.abc import Sequence

from alembic import op

revision: str = "e2b090673a78"
down_revision: str | Sequence[str] | None = "c6b7bc51c1d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Move collection metadata and grants into the resource tables."""
    op.execute(
        "LOCK TABLE question_collection, question_collection_access, "
        "resource, resource_access IN ACCESS EXCLUSIVE MODE"
    )
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM question_collection_access AS ca
                JOIN question_collection AS c ON c.id = ca.collection_id
                WHERE ca.access_level = 'OWNER'
                  AND ca.developer_id IS DISTINCT FROM c.owner_id
            ) THEN
                RAISE EXCEPTION
                    'A legacy OWNER grant conflicts with question_collection.owner_id';
            END IF;
        END;
        $$
    """)
    op.execute("""
        INSERT INTO resource (id, type, status, owner_id, created_at, updated_at)
        SELECT c.id, 'COLLECTION',
               COALESCE(c.status::text::resource_status, 'DRAFT'),
               c.owner_id,
               c.created_at AT TIME ZONE 'UTC',
               c.updated_at AT TIME ZONE 'UTC'
        FROM question_collection AS c
    """)
    op.execute("""
        INSERT INTO resource_access (
            id, resource_id, granted_to_id, granted_by_id,
            access_level, created_at, updated_at
        )
        SELECT ca.id, ca.collection_id, ca.developer_id, ca.granted_by_id,
               ca.access_level::text::resource_access_level,
               ca.created_at AT TIME ZONE 'UTC',
               ca.updated_at AT TIME ZONE 'UTC'
        FROM question_collection_access AS ca
        WHERE ca.access_level <> 'OWNER'
    """)

    op.execute("DROP VIEW IF EXISTS dashboard_with_collections")
    op.execute("DROP VIEW IF EXISTS question_table_view")
    op.create_foreign_key(
        "fk_collection_resource", "question_collection", "resource", ["id"], ["id"]
    )
    op.drop_table("question_collection_access")
    op.drop_index("ix_question_collection_id", table_name="question_collection")
    op.drop_constraint(
        "question_collection_owner_id_fkey", "question_collection", type_="foreignkey"
    )
    for column in ("owner_id", "status", "created_at", "updated_at"):
        op.drop_column("question_collection", column)

    op.execute("ALTER INDEX ix_question_collection_title RENAME TO ix_collection_title")
    op.execute(
        "ALTER INDEX ix_question_collection_parent_id RENAME TO ix_collection_parent_id"
    )
    op.rename_table("question_collection", "collection")


def downgrade() -> None:
    """Restore the legacy collection schema, grants, and views."""
    op.execute(
        "LOCK TABLE collection, resource, resource_access IN ACCESS EXCLUSIVE MODE"
    )
    op.rename_table("collection", "question_collection")
    op.execute("ALTER INDEX ix_collection_title RENAME TO ix_question_collection_title")
    op.execute(
        "ALTER INDEX ix_collection_parent_id RENAME TO ix_question_collection_parent_id"
    )
    op.execute("""
        ALTER TABLE question_collection
            ADD COLUMN owner_id uuid,
            ADD COLUMN status status,
            ADD COLUMN created_at timestamp,
            ADD COLUMN updated_at timestamp,
            ADD CONSTRAINT question_collection_owner_id_fkey
                FOREIGN KEY (owner_id) REFERENCES developer_profile (id)
    """)
    op.execute("""
        UPDATE question_collection AS c
        SET owner_id = r.owner_id,
            status = r.status::text::status,
            created_at = r.created_at AT TIME ZONE 'UTC',
            updated_at = r.updated_at AT TIME ZONE 'UTC'
        FROM resource AS r
        WHERE r.id = c.id AND r.type = 'COLLECTION'
    """)
    op.alter_column("question_collection", "created_at", nullable=False)
    op.alter_column("question_collection", "updated_at", nullable=False)
    op.create_index("ix_question_collection_id", "question_collection", ["id"])

    op.execute("""
        CREATE TABLE question_collection_access (
            id uuid PRIMARY KEY,
            collection_id uuid NOT NULL
                REFERENCES question_collection (id) ON DELETE CASCADE,
            developer_id uuid NOT NULL REFERENCES developer_profile (id),
            access_level accesslevel NOT NULL,
            created_at timestamp NOT NULL,
            updated_at timestamp NOT NULL,
            granted_by_id uuid REFERENCES developer_profile (id),
            CONSTRAINT uq_question_collection_access_collection_developer
                UNIQUE (collection_id, developer_id)
        )
    """)
    op.create_index(
        "ix_question_collection_access_id", "question_collection_access", ["id"]
    )
    op.execute("""
        CREATE UNIQUE INDEX uq_question_collection_access_one_owner_per_collection
        ON question_collection_access (collection_id)
        WHERE access_level = 'OWNER'
    """)
    op.execute("""
        INSERT INTO question_collection_access (
            id, collection_id, developer_id, granted_by_id,
            access_level, created_at, updated_at
        )
        SELECT ra.id, ra.resource_id, ra.granted_to_id, ra.granted_by_id,
               ra.access_level::text::accesslevel,
               ra.created_at AT TIME ZONE 'UTC',
               ra.updated_at AT TIME ZONE 'UTC'
        FROM resource_access AS ra
        JOIN question_collection AS c ON c.id = ra.resource_id
        JOIN resource AS r ON r.id = ra.resource_id AND r.type = 'COLLECTION'
    """)
    op.drop_constraint(
        "fk_collection_resource", "question_collection", type_="foreignkey"
    )
    op.execute("""
        DELETE FROM resource AS r
        USING question_collection AS c
        WHERE r.id = c.id AND r.type = 'COLLECTION'
    """)
    _restore_views()


def _restore_views() -> None:
    """Recreate the views from the preceding revision."""
    op.execute("""
        CREATE VIEW question_table_view AS
        SELECT q.id AS question_id, dp.user_id, dp.id AS developer_profile_id,
               q.title, i.id AS institution_id, i.name AS institution,
               u.email AS created_by, q."isAdaptive", r.status::text::status AS status,
               array_agg(DISTINCT t.name::text ORDER BY t.name::text) AS topics,
               array_agg(DISTINCT qt.name::text ORDER BY qt.name::text) AS question_type,
               COALESCE(
                   array_agg(DISTINCT qr.language::text ORDER BY qr.language::text)
                       FILTER (WHERE qr.language IS NOT NULL),
                   ARRAY[]::text[]
               ) AS available_runtimes,
               r.created_at AT TIME ZONE 'UTC' AS created_at,
               r.updated_at AT TIME ZONE 'UTC' AS updated_at
        FROM question AS q
        JOIN resource AS r ON r.id = q.id AND r.type = 'QUESTION'
        JOIN developer_profile AS dp ON dp.id = r.owner_id
        JOIN "user" AS u ON u.id = dp.user_id
        LEFT JOIN institution AS i ON i.id = u.institution_id
        LEFT JOIN question_topic_link AS tl ON tl.question_id = q.id
        LEFT JOIN topic AS t ON t.id = tl.topic_id
        LEFT JOIN question_qtype_link AS qtl ON qtl.question_id = q.id
        LEFT JOIN question_type AS qt ON qt.id = qtl.qtype_id
        LEFT JOIN question_runtime AS qr ON qr.question_id = q.id
        GROUP BY q.id, dp.id, u.id, i.id, r.id
    """)
    op.execute("""
        CREATE VIEW dashboard_with_collections AS
        SELECT qt.*, qcl.collection_id, qc.title AS collection_title
        FROM question_table_view AS qt
        LEFT JOIN question_collection_link AS qcl ON qcl.question_id = qt.question_id
        LEFT JOIN question_collection AS qc ON qc.id = qcl.collection_id
    """)
