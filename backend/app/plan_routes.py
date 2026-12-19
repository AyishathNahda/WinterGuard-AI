from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel

from .air_quality import AirProvider
from .air_quality_routes import get_air_provider
from .explanations import explain
from .forecast_service import aggregate
from .locations import Coordinates
from .planning_models import PlanRequest, PlanResponse
from .riskshield.ranking import plan_activity
from .weather import WeatherProvider
from .weather_routes import get_weather_provider

PLAN_PATH = "/api/v1/plans"
PRIVATE = {"Cache-Control": "no-store"}


class ErrorDetail(BaseModel):
    detail: str


class PrivateRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def private(request: Request) -> Response:
            try:
                response = await handle(request)
            except RequestValidationError as exc:
                # Never echo input values or arbitrary client-supplied keys.
                fields = sorted({e["loc"][1] for e in exc.errors()
                                 if len(e["loc"]) > 1 and e["loc"][1] in PlanRequest.model_fields})
                detail = "Invalid planning request" + (" for " + ", ".join(fields) if fields else "")
                raise HTTPException(422, detail, headers=PRIVATE) from None
            except HTTPException:
                raise
            except TimeoutError:
                raise HTTPException(504, "Planning timed out.", headers=PRIVATE) from None
            except Exception:
                raise HTTPException(500, "Unable to generate plan.", headers=PRIVATE) from None
            response.headers.update(PRIVATE)
            return response

        return private


plan_router = APIRouter(tags=["Activity planning"], route_class=PrivateRoute)


@plan_router.post(PLAN_PATH, responses={
    422: {"model": ErrorDetail}, 500: {"model": ErrorDetail},
    503: {"model": PlanResponse, "description": "Required forecast provider unavailable"},
    504: {"model": ErrorDetail},
})
async def create_plan(
    request: PlanRequest,
    weather: Annotated[WeatherProvider, Depends(get_weather_provider)],
    air: Annotated[AirProvider, Depends(get_air_provider)],
    response: Response,
) -> PlanResponse:
    """Rank outdoor windows using the forecast location's timezone and server clock."""
    point = Coordinates(latitude=request.latitude, longitude=request.longitude)
    data = await aggregate(point, weather, air)
    plan = plan_activity(data, activity=request.activity, duration_minutes=request.duration_minutes,
                         period=request.period, preferences=request.preferences, reference=datetime.now(UTC))
    result = explain(request, data, plan)
    if result.status == "provider_unavailable":
        response.status_code = 503
    return result
