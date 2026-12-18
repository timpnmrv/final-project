from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import AwareDatetime

from app.routers.auth import current_user
from app.schemas import Availability, Booking, BookingCreate, BookingList, BookingStatus, Id
from app.services import bookings


router = APIRouter(tags=["bookings"])


@router.post("/bookings", response_model=Booking, status_code=201)
async def create(
    data: BookingCreate,
    request: Request,
    response: Response,
    key: UUID = Header(alias="Idempotency-Key"),
    user=Depends(current_user),
):
    row = await bookings.create(user.id, key, data, request.app.state.calendar)
    response.headers["Location"] = f"/api/v1/bookings/{row['id']}"
    return row


@router.get("/bookings", response_model=BookingList)
async def find(
    resource_id: Id | None = None,
    status: BookingStatus | None = None,
    start: AwareDatetime | None = Query(None, alias="from"),
    end: AwareDatetime | None = Query(None, alias="to"),
    sort: str = "starts_at",
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0, le=2**63 - 1),
    user=Depends(current_user),
):
    return await bookings.find(user.id, resource_id, status, start, end, sort, limit, offset)


@router.get("/bookings/{booking_id}", response_model=Booking)
async def get(booking_id: Id, user=Depends(current_user)):
    return await bookings.get(user.id, booking_id)


@router.post("/bookings/{booking_id}/confirm", response_model=Booking)
async def confirm(booking_id: Id, user=Depends(current_user)):
    return await bookings.change(user.id, booking_id, "confirmed")


@router.post("/bookings/{booking_id}/cancel", response_model=Booking)
async def cancel(booking_id: Id, user=Depends(current_user)):
    return await bookings.change(user.id, booking_id, "cancelled")


@router.get("/resources/{resource_id}/availability", response_model=Availability)
async def availability(
    resource_id: Id,
    day: date = Query(alias="date", gt=date.min, lt=date.max),
    user=Depends(current_user),
):
    return await bookings.availability(resource_id, day)
