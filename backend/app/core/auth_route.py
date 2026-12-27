from collections.abc import Callable

from fastapi import HTTPException, Request, Response
from fastapi.exception_handlers import (
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.core.auth_http import prevent_auth_caching


def safe_error_text(value: str) -> str:
    return value.encode(
        "utf-8",
        errors="replace",
    ).decode("utf-8")


async def safe_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> Response:
    try:
        return await request_validation_exception_handler(
            request,
            exc,
        )

    except ValueError:
        # UnicodeEncodeErrorや非有限数などにより、
        # 通常のJSONエラー応答を生成できない場合のフォールバック。
        errors = []

        for error in exc.errors():
            location = [
                value if isinstance(value, int) else safe_error_text(str(value))
                for value in error.get("loc", ())
            ]

            errors.append(
                {
                    "type": safe_error_text(
                        str(error.get("type", "value_error")),
                    ),
                    "loc": location,
                    "msg": safe_error_text(
                        str(error.get("msg", "Invalid input.")),
                    ),
                },
            )

        return JSONResponse(
            status_code=422,
            content={"detail": errors},
        )


class PrivateRoute(APIRoute):
    redact_validation_errors = False

    def get_route_handler(self) -> Callable:
        original_handler = super().get_route_handler()

        async def private_route_handler(
            request: Request,
        ) -> Response:
            try:
                response = await original_handler(request)

            except RequestValidationError as exc:
                if self.redact_validation_errors:
                    response = JSONResponse(
                        status_code=422,
                        content={"detail": "Invalid authentication request."},
                    )
                else:
                    response = await safe_validation_exception_handler(
                        request,
                        exc,
                    )

            except HTTPException as exc:
                exc.headers = {
                    **(exc.headers or {}),
                    "Cache-Control": "no-store",
                    "Referrer-Policy": "no-referrer",
                }
                raise

            prevent_auth_caching(response)

            return response

        return private_route_handler


class AuthRoute(PrivateRoute):
    redact_validation_errors = True
