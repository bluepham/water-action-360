"""Initial WATER ACTION 360 32-table relational schema (PostgreSQL/PostGIS & SQLite compatible)

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-09
"""
from alembic import op
from app.core.database import Base
import app.models.entities  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
