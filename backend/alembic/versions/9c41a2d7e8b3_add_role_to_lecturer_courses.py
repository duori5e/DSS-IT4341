"""Add role to lecturer courses."""

import sqlalchemy as sa
from alembic import op


revision = "9c41a2d7e8b3"
down_revision = "367ec6d986f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("lecturer_courses", sa.Column("role", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("lecturer_courses", "role")
