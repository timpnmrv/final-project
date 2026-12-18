from sqlalchemy import text


async def page(db, query, params, order, limit, offset):
    # query и order собираются только из заранее заданных фрагментов SQL.
    total = await db.scalar(text("SELECT count(*) " + query), params)
    limit = min(limit, 100)
    sql = "SELECT * " + query + " ORDER BY " + order + " LIMIT :limit OFFSET :offset"
    rows = await db.execute(text(sql), {**params, "limit": limit, "offset": offset})
    return {
        "data": rows.mappings().all(),
        "pagination": {
            "total": total, "limit": limit, "offset": offset,
            "has_more": offset + limit < total,
        },
    }
