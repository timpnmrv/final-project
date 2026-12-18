import asyncio
import logging
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI
from sqlalchemy.exc import SQLAlchemyError

from app.calendar import Calendar
from app.db import engine, settings
from app.handlers import handlers
from app.routers import auth, bookings, equipment, resources
from app.services.bookings import expire


async def cancel_expired():
    while True:
        try:
            await expire()
        except SQLAlchemyError:
            logging.exception("Не удалось проверить просроченные брони")
        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app):
    timeout = httpx.Timeout(2.0, connect=1.0, read=2.0)
    async with httpx.AsyncClient(base_url=settings.calendar_base_url, timeout=timeout) as client:
        app.state.calendar = Calendar(client)
        task = asyncio.create_task(cancel_expired())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            await engine.dispose()


app = FastAPI(title="Бронирование переговорок", exception_handlers=handlers, lifespan=lifespan)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(resources.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")
app.include_router(equipment.router, prefix="/api/v1")


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}
