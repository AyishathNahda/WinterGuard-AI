from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from starlette.types import ASGIApp, Receive, Scope, Send

from .air_quality_routes import air_router
from .config import Settings
from .current_routes import CURRENT_PATH, current_router
from .forecast_routes import forecast_router
from .location_routes import router
from .plan_routes import PLAN_PATH, plan_router
from .weather_routes import weather_router, protect_logs


class LocalCors:
    def __init__(self, app: ASGIApp, origins: list[str]):
        self.read = CORSMiddleware(app, allow_origins=origins, allow_methods=["GET"])
        self.post = CORSMiddleware(app, allow_origins=origins, allow_methods=["POST"])

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        middleware = self.post if scope.get("path") in (PLAN_PATH, CURRENT_PATH) else self.read
        await middleware(scope, receive, send)


class HealthResponse(BaseModel):
    name: str
    version: str
    status: Literal["ok"] = "ok"


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    api = FastAPI(title=config.app_name, version=config.version)
    api.add_middleware(LocalCors, origins=config.origins)

    @api.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(name=config.app_name, version=config.version)

    protect_logs()
    api.include_router(router)
    api.include_router(weather_router)
    api.include_router(air_router)
    api.include_router(forecast_router)
    api.include_router(plan_router)
    api.include_router(current_router)
    return api


app = create_app()
