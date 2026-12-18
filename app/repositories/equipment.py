from sqlalchemy import text

from app.repositories.pages import page


async def add(db, resource_id, kind):
    query = text("""
        INSERT INTO equipment (resource_id, kind) VALUES (:room, :kind)
        ON CONFLICT DO NOTHING RETURNING *
    """)
    result = await db.execute(query, {"room": resource_id, "kind": kind})
    return result.mappings().first()


async def in_room(db, resource_id):
    query = text("SELECT * FROM equipment WHERE resource_id = :room ORDER BY kind")
    result = await db.execute(query, {"room": resource_id})
    return result.mappings().all()


async def rooms(db, kind, limit, offset):
    query = """
        FROM resources WHERE is_active
        AND id IN (SELECT resource_id FROM equipment WHERE kind = :kind)
    """
    return await page(db, query, {"kind": kind}, "id", limit, offset)
