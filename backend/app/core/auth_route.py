from collections.abc import Callable

from fastapi import HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.core.auth_http import prevent_auth_caching


class AuthRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_handler = super().get_route_handler()

        async def auth_route_handler(
            request: Request,
        ) -> Response:
            try:
                response = await original_handler(request)

            except RequestValidationError:
                response = JSONResponse(
                    status_code=422,
                    content={"detail": "Invalid authentication request."},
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

        return auth_route_handler
