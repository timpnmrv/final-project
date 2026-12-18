from sqlalchemy import text

from app.repositories.pages import page


async def lock_user(db, user_id):
    await db.execute(text("SELECT id FROM users WHERE id = :id FOR UPDATE"), {"id": user_id})


async def previous(db, user_id, key):
    query = text("SELECT * FROM bookings WHERE user_id = :user AND request_key = :key")
    result = await db.execute(query, {"user": user_id, "key": key})
    return result.mappings().first()


async def active_count(db, user_id):
    query = text("""
        SELECT count(*) FROM bookings
        WHERE user_id = :user AND status <> 'cancelled' AND ends_at > now()
    """)
    return await db.scalar(query, {"user": user_id})


async def occupied(db, resource_id, start, end):
    query = text("""
        SELECT starts_at, ends_at FROM bookings
        WHERE resource_id = :room AND status <> 'cancelled'
          AND starts_at < :finish AND ends_at > :start
        ORDER BY starts_at
    """)
    result = await db.execute(query, {"room": resource_id, "start": start, "finish": end})
    return result.all()


async def add(db, user_id, key, data, stale):
    query = text("""
        INSERT INTO bookings (user_id, request_key, resource_id, starts_at, ends_at,
                              comment, calendar_data_stale)
        VALUES (:user, :key, :resource_id, :starts_at, :ends_at, :comment, :stale)
        RETURNING *
    """)
    params = data.model_dump()
    params.update(user=user_id, key=key, stale=stale)
    result = await db.execute(query, params)
    return result.mappings().one()


async def get(db, booking_id, lock=False):
    sql = "SELECT * FROM bookings WHERE id = :id"
    if lock:
        sql += " FOR UPDATE"
    result = await db.execute(text(sql), {"id": booking_id})
    return result.mappings().first()


async def change(db, booking_id, new_status):
    query = text("UPDATE bookings SET status = :value WHERE id = :id RETURNING *")
    result = await db.execute(query, {"value": new_status, "id": booking_id})
    return result.mappings().one()


async def expire(db):
    await db.execute(text("""
        UPDATE bookings SET status = 'cancelled'
        WHERE status = 'pending' AND created_at <= now() - interval '15 minutes'
    """))


async def find(db, user_id, room, state, start, end, order, limit, offset):
    sql = "FROM bookings WHERE user_id = :user"
    params = {"user": user_id}
    if room is not None:
        sql += " AND resource_id = :room"
        params["room"] = room
    if state is not None:
        sql += " AND status = :state"
        params["state"] = state
    if start is not None:
        sql += " AND starts_at >= :start"
        params["start"] = start
    if end is not None:
        sql += " AND starts_at < :finish"
        params["finish"] = end
    return await page(db, sql, params, order, limit, offset)
