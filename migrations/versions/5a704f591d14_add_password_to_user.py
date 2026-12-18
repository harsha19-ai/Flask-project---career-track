
"""Add user relationship and authentication tables."""

from alembic import op
import sqlalchemy as sa


revision = "5a704f591d14"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("job_applications") as batch_op:
        batch_op.add_column(
            sa.Column("user_id", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_job_applications_user_id_users",
            "users",
            ["user_id"],
            ["id"]
        )

    with op.batch_alter_table("job_applications") as batch_op:
        batch_op.alter_column(
            "user_id",
            existing_type=sa.Integer(),
            nullable=False
        )


def downgrade():
    with op.batch_alter_table("job_applications") as batch_op:
        batch_op.drop_constraint(
            "fk_job_applications_user_id_users",
            type_="foreignkey"
        )
        batch_op.drop_column("user_id")
