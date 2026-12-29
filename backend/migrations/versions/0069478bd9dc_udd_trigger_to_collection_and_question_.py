"""Update resource timestamps when collection or question rows change.

Revision ID: 0069478bd9dc
Revises: 3a6c463b1cb2
Create Date: 2026-12-18 13:06:38.525642
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0069478bd9dc"
down_revision: str | Sequence[str] | None = "3a6c463b1cb2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Update parent resource timestamps after subtype row changes."""
    op.execute("""
        CREATE FUNCTION public.update_time_on_resource_subtype_change()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            UPDATE public.resource
            SET updated_at = clock_timestamp()
            WHERE id = NEW.id;

            RETURN NEW;
        END;
        $$;
    """)

    for table in ("collection", "question"):
        op.execute(f"""
            CREATE TRIGGER {table}_resource_updated_at
            AFTER UPDATE ON public.{table}
            FOR EACH ROW
            WHEN (OLD.* IS DISTINCT FROM NEW.*)
            EXECUTE FUNCTION
                public.update_time_on_resource_subtype_change();
        """)


def downgrade() -> None:
    """Remove subtype timestamp triggers and their shared function."""
    for table in ("question", "collection"):
        op.execute(f"""
            DROP TRIGGER {table}_resource_updated_at
            ON public.{table};
        """)

    op.execute("""
        DROP FUNCTION public.update_time_on_resource_subtype_change();
    """)
