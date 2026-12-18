from app.db import Session
from app.errors import ServiceError
from app.repositories import resources
from app.services.auth import check_admin


async def create(user, data):
    check_admin(user)
    async with Session.begin() as db:
        return await resources.add(db, data)


async def require_room(db, resource_id):
    room = await resources.get(db, resource_id)
    if room is None:
        raise ServiceError("NOT_FOUND", "Переговорка не найдена")
    return room


async def get(resource_id):
    async with Session() as db:
        return await require_room(db, resource_id)


async def find(is_active, limit, offset):
    async with Session() as db:
        return await resources.find(db, is_active, limit, offset)
