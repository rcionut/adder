from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enums idempotently
    op.execute("""
    DO $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'taskstatus') THEN
            CREATE TYPE taskstatus AS ENUM
                ('CREATED','QUEUED','RUNNING','SUCCESS','FAILED','CANCELED','RETRYING');
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'schedulekind') THEN
            CREATE TYPE schedulekind AS ENUM ('ONE_OFF','CRON');
        END IF;
    END$$;
    """)

    # Use existing enums on columns; DO NOT create them implicitly
    taskstatus = postgresql.ENUM(
        "CREATED", "QUEUED", "RUNNING", "SUCCESS", "FAILED", "CANCELED", "RETRYING",
        name="taskstatus", create_type=False
    )
    schedulekind = postgresql.ENUM(
        "ONE_OFF", "CRON", name="schedulekind", create_type=False
    )

    op.create_table(
        "tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("a", sa.Numeric(38, 10), nullable=False),
        sa.Column("b", sa.Numeric(38, 10), nullable=False),
        sa.Column("result", sa.Numeric(38, 10)),
        sa.Column("status", taskstatus, nullable=False, server_default="CREATED"),
        sa.Column("celery_task_id", sa.String(128)),
        sa.Column("idempotency_key", sa.String(190), unique=True),
        sa.Column("priority", sa.Integer(), server_default="0"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("queued_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("finished_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("error", sa.Text()),
    )

    op.create_table(
        "task_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "task_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tasks.id", ondelete="CASCADE"),
            unique=True,
        ),
        sa.Column("value", sa.Numeric(38, 10), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )
    op.create_index("ix_task_results_task_id", "task_results", ["task_id"], unique=True)

    op.create_table(
        "schedules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("kind", schedulekind, nullable=False),
        sa.Column("run_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("cron", sa.String(128)),
        sa.Column("a", sa.Numeric(38, 10), nullable=False),
        sa.Column("b", sa.Numeric(38, 10), nullable=False),
        sa.Column("priority", sa.Integer(), server_default="0"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")),
        sa.Column("last_enqueued_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("next_run_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.CheckConstraint(
            "(kind = 'ONE_OFF' AND run_at IS NOT NULL AND cron IS NULL) OR "
            "(kind = 'CRON' AND cron IS NOT NULL)",
            name="schedule_kind_fields_check",
        ),
    )


def downgrade() -> None:
    op.drop_index("ix_task_results_task_id", table_name="task_results")
    op.drop_table("task_results")
    op.drop_table("schedules")
    op.drop_table("tasks")
    # Drop enums only if they exist (and after dependent tables are gone)
    op.execute('DROP TYPE IF EXISTS taskstatus')
    op.execute('DROP TYPE IF EXISTS schedulekind')
