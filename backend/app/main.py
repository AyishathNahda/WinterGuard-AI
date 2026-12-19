from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .air_quality_routes import air_router
from .config import Settings
from .forecast_routes import forecast_router
from .location_routes import router
from .weather_routes import weather_router, protect_logs


class HealthResponse(BaseModel):
    name: str
    version: str
    status: Literal["ok"] = "ok"


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    api = FastAPI(title=config.app_name, version=config.version)
    api.add_middleware(
        CORSMiddleware, allow_origins=config.origins, allow_methods=["GET"],
        allow_credentials=False,
    )

    @api.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(name=config.app_name, version=config.version)

    protect_logs()
    api.include_router(router)
    api.include_router(weather_router)
    api.include_router(air_router)
    api.include_router(forecast_router)
    return api


app = create_app()
