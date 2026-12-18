from sqlalchemy import text


async def check_password(db, username, password):
    query = text("""
        SELECT id FROM users
        WHERE username = :username AND password_hash = crypt(:password, password_hash)
    """)
    return await db.scalar(query, {"username": username, "password": password})


async def save_token(db, user_id, token_hash):
    query = text("INSERT INTO tokens (user_id, token_hash) VALUES (:user, :token)")
    await db.execute(query, {"user": user_id, "token": token_hash})


async def by_token(db, token_hash):
    query = text("""
        SELECT users.id, users.is_admin FROM users JOIN tokens ON users.id = tokens.user_id
        WHERE tokens.token_hash = :token AND tokens.expires_at > now()
    """)
    result = await db.execute(query, {"token": token_hash})
    return result.first()
