from app.db import Session
from app.errors import ServiceError
from app.repositories import equipment
from app.services.auth import check_admin
from app.services.resources import require_room


async def add(user, resource_id, kind):
    check_admin(user)
    async with Session.begin() as db:
        room = await require_room(db, resource_id)
        if not room["is_active"]:
            raise ServiceError("RESOURCE_INACTIVE", "Переговорка неактивна")
        item = await equipment.add(db, resource_id, kind)
        if item is None:
            raise ServiceError("EQUIPMENT_EXISTS", "Такое оборудование уже есть")
        return item


async def in_room(resource_id):
    async with Session() as db:
        await require_room(db, resource_id)
        return await equipment.in_room(db, resource_id)


async def rooms(kind, limit, offset):
    async with Session() as db:
        return await equipment.rooms(db, kind, limit, offset)
