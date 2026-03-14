"""add langgraph checkpoints

Revision ID: 200000000000
Revises: 100000000000
Create Date: 2026-03-14 01:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '200000000000'
down_revision: Union[str, None] = '100000000000'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # We rely on LangGraph's AsyncPostgresSaver `setup()` method to actually 
    # create the checkpoints tables (checkpoints, checkpoint_blobs, checkpoint_writes).
    # But to track the migration state cleanly in Alembic without conflicting, 
    # we can leave this mostly empty or execute the setup SQL directly.
    # We will let the AI orchestrator's startup routine handle the table creation.
    pass

def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS checkpoint_writes;")
    op.execute("DROP TABLE IF EXISTS checkpoint_blobs;")
    op.execute("DROP TABLE IF EXISTS checkpoints;")
    op.execute("DROP TABLE IF EXISTS checkpoint_migrations;")
