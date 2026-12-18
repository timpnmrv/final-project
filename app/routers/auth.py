from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer

from app.schemas import Login, Token
from app.services import auth


router = APIRouter(tags=["auth"])
bearer = HTTPBearer(auto_error=False)


async def current_user(credentials=Depends(bearer)):
    token = credentials.credentials if credentials else ""
    return await auth.authenticate(token)


@router.post("/auth/token", response_model=Token)
async def login(data: Login):
    return await auth.login(data)
