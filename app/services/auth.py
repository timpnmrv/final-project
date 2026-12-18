import hashlib
import secrets

from app.db import Session
from app.errors import ServiceError
from app.repositories import users


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


async def login(data):
    async with Session.begin() as db:
        user_id = await users.check_password(db, data.username, data.password)
        if user_id is None:
            raise ServiceError("UNAUTHORIZED", "Неверный логин или пароль")
        token = secrets.token_urlsafe(32)
        await users.save_token(db, user_id, digest(token))
        return {"access_token": token}


async def authenticate(token):
    async with Session() as db:
        user = await users.by_token(db, digest(token))
    if user is None:
        raise ServiceError("UNAUTHORIZED", "Требуется действующий токен")
    return user


def check_admin(user):
    if not user.is_admin:
        raise ServiceError("FORBIDDEN", "Требуются права администратора")
