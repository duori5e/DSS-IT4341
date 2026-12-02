"""Store teaching shifts and the full timetable for each class."""

import sqlalchemy as sa
from alembic import op


revision = "b7a4c396e021"
down_revision = "9c41a2d7e8b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "classes", "period", existing_type=sa.Integer(), type_=sa.String(),
        postgresql_using="period::text",
    )
    op.create_table(
        "class_sessions",
        sa.Column("class_id", sa.String(), sa.ForeignKey("classes.class_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("session_no", sa.Integer(), primary_key=True),
        sa.Column("day", sa.Integer(), nullable=False),
        sa.Column("start_minute", sa.Integer(), nullable=False),
        sa.Column("end_minute", sa.Integer(), nullable=False),
        sa.Column("period", sa.String()),
        sa.Column("weeks", sa.JSON(), nullable=False),
        sa.Column("room", sa.String()),
        sa.Column("session_periods", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("class_sessions")
    op.alter_column(
        "classes", "period", existing_type=sa.String(), type_=sa.Integer(),
        postgresql_using=(
            "CASE WHEN period ~ '^-?[0-9]{1,10}$' "
            "THEN CASE WHEN period::bigint BETWEEN -2147483648 AND 2147483647 "
            "THEN period::integer END END"
        ),
    )
