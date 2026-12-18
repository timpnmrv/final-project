from fastapi import APIRouter, Depends, Query

from app.routers.auth import current_user
from app.schemas import Equipment, EquipmentCreate, EquipmentKind, Id, ResourceList
from app.services import equipment


router = APIRouter(tags=["equipment"])


@router.post("/resources/{resource_id}/equipment", response_model=Equipment, status_code=201)
async def add(resource_id: Id, data: EquipmentCreate, user=Depends(current_user)):
    return await equipment.add(user, resource_id, data.kind)


@router.get("/resources/{resource_id}/equipment", response_model=list[Equipment])
async def in_room(resource_id: Id, user=Depends(current_user)):
    return await equipment.in_room(resource_id)


@router.get("/equipment/{kind}/resources", response_model=ResourceList)
async def rooms(
    kind: EquipmentKind,
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0, le=2**63 - 1),
    user=Depends(current_user),
):
    return await equipment.rooms(kind, limit, offset)
