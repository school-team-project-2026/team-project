from collections.abc import Callable

from fastapi import HTTPException, Request, Response
from fastapi.exception_handlers import (
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.core.auth_http import prevent_auth_caching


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
                    response = await request_validation_exception_handler(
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
