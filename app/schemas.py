from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field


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
