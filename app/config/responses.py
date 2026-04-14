from typing import Any
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def success_response(
    data: Any = None,
    message: str = "Success",
    status_code: int = 200,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder({
            "status": "success",
            "status_code": status_code,
            "message": message,
            "data": data,
            "detail": None,
        }),
    )


def error_response(
    error: str,
    status_code: int,
    detail: Any = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            # "status": "error",
            # "status_code": status_code,
            "error": error,
            # "data": None,
            # "detail": detail,
        },
    )