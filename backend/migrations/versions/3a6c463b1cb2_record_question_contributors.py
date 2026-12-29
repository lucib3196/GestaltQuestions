"""Record the contributor on question collection links."""

import sqlalchemy as sa
from alembic import op

revision = "3a6c463b1cb2"
down_revision = "e2b090673a78"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Attribute existing links only when both resources share an owner."""
    with op.batch_alter_table("question_collection_link") as batch:
        batch.add_column(sa.Column("contributed_by_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_question_collection_link_contributor",
            "developer_profile",
            ["contributed_by_id"],
            ["id"],
        )
    op.execute("""
        UPDATE question_collection_link AS link
        SET contributed_by_id = question.owner_id
        FROM resource AS question, resource AS collection
        WHERE question.id = link.question_id
          AND collection.id = link.collection_id
          AND question.owner_id = collection.owner_id
          AND question.owner_id IS NOT NULL
    """)


def downgrade() -> None:
    """Remove contributor attribution while keeping memberships."""
    with op.batch_alter_table("question_collection_link") as batch:
        batch.drop_constraint(
            "fk_question_collection_link_contributor", type_="foreignkey"
        )
        batch.drop_column("contributed_by_id")
