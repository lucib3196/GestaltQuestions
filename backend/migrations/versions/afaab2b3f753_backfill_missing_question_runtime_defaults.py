"""Backfill missing question runtime defaults."""

from collections.abc import Sequence

from alembic import op

revision: str = "afaab2b3f753"
down_revision: str | Sequence[str] | None = "0069478bd9dc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Assign a default to questions with enabled runtimes but no default."""
    op.execute("""
        WITH ranked_runtimes AS (
            SELECT
                runtime.id,
                ROW_NUMBER() OVER (
                    PARTITION BY runtime.question_id
                    ORDER BY
                        CASE runtime.language
                            WHEN 'JAVASCRIPT' THEN 1
                            WHEN 'PYTHON' THEN 2
                            ELSE 3
                        END,
                        runtime.id
                ) AS runtime_rank
            FROM question_runtime AS runtime
            WHERE runtime.enabled = TRUE
              AND NOT EXISTS (
                  SELECT 1
                  FROM question_runtime AS existing
                  WHERE existing.question_id = runtime.question_id
                    AND existing.enabled = TRUE
                    AND existing.is_default = TRUE
              )
        )
        UPDATE question_runtime
        SET is_default = TRUE
        WHERE id IN (
            SELECT id
            FROM ranked_runtimes
            WHERE runtime_rank = 1
        )
    """)


def downgrade() -> None:
    """Preserve defaults because their original source cannot be recovered."""
    pass
