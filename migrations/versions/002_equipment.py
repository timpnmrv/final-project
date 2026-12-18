"""Оборудование в переговорках."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
        CREATE TABLE equipment (
            resource_id bigint NOT NULL REFERENCES resources,
            kind text NOT NULL CHECK (kind IN ('projector', 'board', 'video')),
            PRIMARY KEY (kind, resource_id)
        )
    """)


def downgrade():
    op.drop_table("equipment")
