"""Пользователи, переговорки и брони."""

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("""
        CREATE TABLE users (
            id bigserial PRIMARY KEY,
            username text UNIQUE NOT NULL,
            password_hash text NOT NULL,
            is_admin boolean NOT NULL DEFAULT false
        )
    """)
    op.execute("""
        INSERT INTO users (username, password_hash, is_admin) VALUES
        ('alice', '$2a$09$nPPrlWjunro/IeE2Q8Gy5urTaoXXcGm2W7fmf2kxW25T65pn9bd3y', false),
        ('bob', '$2a$09$BEaBaQgxDVv3qNO/Z0kad.axEWsKK/f5CUixYbDvOx53WU//PPTIa', false),
        ('admin', '$2a$09$9xu2oRSjSXE3Y0yjUVTX5.Itj37zhCsDKDzU9UuJ/fbWaeQpQOR/y', true)
    """)
    op.execute("""
        CREATE TABLE tokens (
            token_hash text PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users,
            expires_at timestamptz NOT NULL DEFAULT now() + interval '1 day'
        )
    """)
    op.execute("""
        CREATE TABLE resources (
            id bigserial PRIMARY KEY,
            name text NOT NULL,
            capacity integer NOT NULL CHECK (capacity BETWEEN 1 AND 500),
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE bookings (
            id bigserial PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users,
            resource_id bigint NOT NULL REFERENCES resources,
            starts_at timestamptz NOT NULL,
            ends_at timestamptz NOT NULL,
            comment text,
            status text NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'cancelled')),
            created_at timestamptz NOT NULL DEFAULT now(),
            calendar_data_stale boolean NOT NULL,
            request_key uuid NOT NULL,
            UNIQUE (user_id, request_key),
            CHECK (starts_at < ends_at),
            CONSTRAINT no_overlap EXCLUDE USING gist (
                resource_id WITH =,
                tstzrange(starts_at, ends_at, '[)') WITH &&
            ) WHERE (status <> 'cancelled')
        )
    """)
    op.execute("CREATE INDEX by_start ON bookings (user_id, starts_at, id)")
    op.execute("CREATE INDEX by_creation ON bookings (user_id, created_at, id)")
    op.execute("CREATE INDEX by_room ON bookings (resource_id, starts_at)")
    op.execute("CREATE INDEX pending_time ON bookings (created_at) WHERE status = 'pending'")


def downgrade():
    op.execute("DROP TABLE bookings, resources, tokens, users")
