from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field


Id = Annotated[int, Field(ge=1, le=2**63 - 1)]


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class ResourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(ge=1, le=500)
    is_active: bool = True


class Resource(ResourceCreate):
    id: int
    created_at: datetime


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool


class ResourceList(BaseModel):
    data: list[Resource]
    pagination: Pagination


BookingStatus = Literal["pending", "confirmed", "cancelled"]


class BookingCreate(BaseModel):
    resource_id: Id
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500)


class Booking(BookingCreate):
    id: int
    user_id: int
    status: BookingStatus
    created_at: datetime
    calendar_data_stale: bool


class BookingList(BaseModel):
    data: list[Booking]
    pagination: Pagination


class Slot(BaseModel):
    starts_at: datetime
    ends_at: datetime


class Availability(BaseModel):
    resource_id: int
    date: date
    slots: list[Slot]


EquipmentKind = Literal["projector", "board", "video"]


class EquipmentCreate(BaseModel):
    kind: EquipmentKind


class Equipment(BaseModel):
    resource_id: int
    kind: EquipmentKind
