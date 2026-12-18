from fastapi import FastAPI

from app.handlers import handlers
from app.routers import auth, resources


app = FastAPI(title="Бронирование переговорок", exception_handlers=handlers)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(resources.router, prefix="/api/v1")


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}
