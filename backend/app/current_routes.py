from collections.abc import AsyncIterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import ConfigDict

from .current import CurrentConditions, current_conditions
from .locations import Coordinates

CURRENT_PATH = "/api/v1/current"
PRIVATE = {"Cache-Control": "no-store"}


class CurrentRequest(Coordinates):
    model_config = ConfigDict(extra="forbid")


class CurrentRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def private(request: Request) -> Response:
            try:
                response = await handle(request)
            except RequestValidationError:
                raise HTTPException(422, "Invalid coordinates.", headers=PRIVATE) from None
            except HTTPException:
                raise
            except Exception:
                raise HTTPException(500, "Current conditions unavailable.", headers=PRIVATE) from None
            response.headers.update(PRIVATE)
            return response

        return private


async def get_client() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient() as client:
        yield client


current_router = APIRouter(tags=["Current conditions"], route_class=CurrentRoute)


@current_router.post(CURRENT_PATH, responses={503: {"model": CurrentConditions}})
async def current(point: CurrentRequest, response: Response,
                  client: Annotated[httpx.AsyncClient, Depends(get_client)]) -> CurrentConditions:
    """Return current outdoor model estimates with independent provider timestamps."""
    result = await current_conditions(client, point)
    if result.status == "unavailable":
        response.status_code = 503
    return result
