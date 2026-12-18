from datetime import datetime, time, timedelta, timezone

from sqlalchemy.exc import IntegrityError

from app.db import Session
from app.errors import ServiceError
from app.repositories import bookings
from app.services.resources import require_room


MSK = timezone(timedelta(hours=3))
ORDER = {
    "starts_at": "starts_at, id",
    "-starts_at": "starts_at DESC, id DESC",
    "created_at": "created_at, id",
    "-created_at": "created_at DESC, id DESC",
}


def check_time(data):
    start = data.starts_at.astimezone(MSK)
    if start <= datetime.now(MSK):
        raise ServiceError("VALIDATION_ERROR", "Начало должно быть в будущем", "starts_at")
    if start.minute % 15 or start.second or start.microsecond:
        raise ServiceError("VALIDATION_ERROR", "Начало с шагом 15 минут", "starts_at")
    duration = data.ends_at - data.starts_at
    if not timedelta(minutes=15) <= duration <= timedelta(hours=8):
        raise ServiceError("VALIDATION_ERROR", "Длительность от 15 минут до 8 часов", "ends_at")


async def check_calendar(calendar, data):
    first = data.starts_at.astimezone(MSK).date()
    # Момент окончания не входит в бронь.
    last = (data.ends_at.astimezone(MSK) - timedelta(microseconds=1)).date()
    stale = False
    for day in sorted({first, last}):
        working, fallback = await calendar.workday(day)
        if not working:
            field = "starts_at" if day == first else "ends_at"
            raise ServiceError("NON_WORKING_DAY", "Выбран нерабочий день", field)
        stale = stale or fallback
    return stale


def replay(old, data):
    for field, value in data.model_dump().items():
        if old[field] != value:
            raise ServiceError("IDEMPOTENCY_MISMATCH", "Ключ использован для другой брони")
    # После создания мог измениться только статус.
    return {**old, "status": "pending"}


async def create(user_id, key, data, calendar):
    async with Session() as db:
        old = await bookings.previous(db, user_id, key)
        if old:
            return replay(old, data)
        room = await require_room(db, data.resource_id)
        if not room["is_active"]:
            raise ServiceError("RESOURCE_INACTIVE", "Переговорка неактивна")

    check_time(data)
    stale = await check_calendar(calendar, data)

    async with Session.begin() as db:
        # Пока ждали календарь, мог пройти другой запрос того же сотрудника.
        await bookings.lock_user(db, user_id)
        old = await bookings.previous(db, user_id, key)
        if old:
            return replay(old, data)
        check_time(data)
        if await bookings.occupied(db, data.resource_id, data.starts_at, data.ends_at):
            raise ServiceError("SLOT_TAKEN", "Это время уже занято")
        if await bookings.active_count(db, user_id) >= 5:
            raise ServiceError("BOOKING_LIMIT_REACHED", "Уже есть пять активных броней")
        try:
            return await bookings.add(db, user_id, key, data, stale)
        except IntegrityError as exc:
            # 23P01 — нарушение ограничения EXCLUDE при одновременной записи.
            if exc.orig.sqlstate == "23P01":
                raise ServiceError("SLOT_TAKEN", "Это время уже занято") from exc
            raise


async def owned(db, user_id, booking_id, lock=False):
    row = await bookings.get(db, booking_id, lock)
    if row is None:
        raise ServiceError("NOT_FOUND", "Бронь не найдена")
    if row["user_id"] != user_id:
        raise ServiceError("FORBIDDEN", "Бронь принадлежит другому сотруднику")
    return row


async def get(user_id, booking_id):
    async with Session() as db:
        return await owned(db, user_id, booking_id)


async def change(user_id, booking_id, target):
    async with Session.begin() as db:
        row = await owned(db, user_id, booking_id, lock=True)
        if row["status"] == "cancelled" or row["status"] == target:
            raise ServiceError("INVALID_STATE", "Недопустимая смена статуса")
        if row["status"] == "pending" and datetime.now(MSK) >= row["created_at"] + timedelta(minutes=15):
            raise ServiceError("INVALID_STATE", "Время подтверждения истекло")
        return await bookings.change(db, booking_id, target)


async def find(user_id, room, state, start, end, sort, limit, offset):
    if sort not in ORDER:
        raise ServiceError("INVALID_REQUEST", "Недопустимая сортировка")
    async with Session() as db:
        return await bookings.find(db, user_id, room, state, start, end, ORDER[sort], limit, offset)


async def availability(resource_id, day):
    start = datetime.combine(day, time.min, tzinfo=MSK)
    end = start + timedelta(days=1)
    async with Session() as db:
        room = await require_room(db, resource_id)
        if not room["is_active"]:
            return {"resource_id": resource_id, "date": day, "slots": []}
        busy = await bookings.occupied(db, resource_id, start, end)

    slots = []
    cursor = start
    for left, right in busy:
        if cursor < left:
            slots.append({"starts_at": cursor, "ends_at": left.astimezone(MSK)})
        cursor = right.astimezone(MSK)
    if cursor < end:
        slots.append({"starts_at": cursor, "ends_at": end})
    return {"resource_id": resource_id, "date": day, "slots": slots}


async def expire():
    async with Session.begin() as db:
        await bookings.expire(db)
