from fastapi import APIRouter, Depends, Query, Response

from app.routers.auth import current_user
from app.schemas import Id, Resource, ResourceCreate, ResourceList
from app.services import resources


router = APIRouter(prefix="/resources", tags=["resources"])


@router.post("", response_model=Resource, status_code=201)
async def create(data: ResourceCreate, response: Response, user=Depends(current_user)):
    room = await resources.create(user, data)
    response.headers["Location"] = f"/api/v1/resources/{room['id']}"
    return room


@router.get("", response_model=ResourceList)
async def find(
    is_active: bool | None = None,
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0, le=2**63 - 1),
    user=Depends(current_user),
):
    return await resources.find(is_active, limit, offset)


@router.get("/{resource_id}", response_model=Resource)
async def get(resource_id: Id, user=Depends(current_user)):
    return await resources.get(resource_id)
