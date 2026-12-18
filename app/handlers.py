from uuid import uuid4

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import ServiceError


CODES = {
    "INVALID_REQUEST": 400,
    "UNAUTHORIZED": 401,
    "FORBIDDEN": 403,
    "NOT_FOUND": 404,
    "SLOT_TAKEN": 409,
    "BOOKING_LIMIT_REACHED": 409,
    "RESOURCE_INACTIVE": 409,
    "EQUIPMENT_EXISTS": 409,
    "IDEMPOTENCY_MISMATCH": 409,
    "INVALID_STATE": 409,
    "NON_WORKING_DAY": 422,
    "VALIDATION_ERROR": 422,
    "INTERNAL_ERROR": 500,
}


def error(code, message, details, number):
    body = {"code": code, "message": message, "details": details, "request_id": str(uuid4())}
    return JSONResponse({"error": body}, status_code=number)


async def service_error(request, exc):
    details = []
    if exc.field:
        details.append({"field": exc.field, "issue": "business_rule", "message": str(exc)})
    return error(exc.code, str(exc), details, CODES[exc.code])


async def validation_error(request, exc):
    details = []
    for item in exc.errors():
        if item["type"] == "json_invalid":
            return error("INVALID_REQUEST", "Некорректный JSON", [], 400)
        field = ".".join(str(part) for part in item["loc"][1:])
        details.append({"field": field, "issue": item["type"], "message": item["msg"]})
    return error("VALIDATION_ERROR", "Проверьте параметры запроса", details, 422)


async def http_error(request, exc):
    code = "NOT_FOUND" if exc.status_code == 404 else "INVALID_REQUEST"
    return error(code, "Запрос недоступен", [], exc.status_code)


async def unexpected_error(request, exc):
    return error("INTERNAL_ERROR", "Внутренняя ошибка сервиса", [], 500)


handlers = {
    ServiceError: service_error,
    RequestValidationError: validation_error,
    HTTPException: http_error,
    Exception: unexpected_error,
}
