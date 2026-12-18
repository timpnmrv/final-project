from sqlalchemy import text

from app.repositories.pages import page


async def add(db, data):
    query = text("""
        INSERT INTO resources (name, capacity, is_active)
        VALUES (:name, :capacity, :is_active) RETURNING *
    """)
    result = await db.execute(query, data.model_dump())
    return result.mappings().one()


async def get(db, resource_id):
    result = await db.execute(text("SELECT * FROM resources WHERE id = :id"), {"id": resource_id})
    return result.mappings().first()


async def find(db, is_active, limit, offset):
    query = "FROM resources"
    params = {}
    if is_active is not None:
        query += " WHERE is_active = :active"
        params["active"] = is_active
    return await page(db, query, params, "id", limit, offset)
