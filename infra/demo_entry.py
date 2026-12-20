"""Offline SAM entry point. Only local fixtures are registered on this application."""
import logging
from functools import cache
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import FastAPI, HTTPException
from mangum import Mangum

from app.air_quality import AirForecast, AirHour
from app.current import CurrentConditions, EstimateSource
from app.current_routes import CurrentRequest
from app.environment import Series, Source, combine
from app.explanations import explain
from app.locations import CityQuery, Coordinates, Location, LocationResults
from app.main import HealthResponse, LocalCors
from app.planning_models import PlanRequest, PlanResponse
from app.riskshield.components import aqi_category
from app.riskshield.ranking import plan_activity
from app.weather import Forecast, Hour

Scenario = Literal["winter", "smog", "snow"]
ZONE = "America/Toronto"
START = datetime(2026, 12, 20, 11, tzinfo=UTC)  # 06:00 local
LABEL = "Toronto, Canada"
POINT = Location(id=1, name="Toronto", country="Canada", country_code="CA",
                 region="Ontario", timezone=ZONE, latitude=43.65, longitude=-79.38)
SOURCE = "WinterGuard synthetic winter scenario"
META = dict(source=SOURCE, source_url="urn:winterguard:synthetic", timezone=ZONE,
            retrieved_at_utc=START)
# Starting at 06:00. A warmer lunch hour trades off against cleaner afternoon air.
FEELS = (-16, -15, -13, -9, -6, -3, 1, 5, 2, -3, -5, -7,
         -8, -9, -10, -11, -12, -13, -14, -15, -16, -16, -16, -16)
AQI = (121, 128, 134, 120, 104, 90, 77, 60, 58, 26, 29, 38,
       50, 62, 67, 72, 75, 80, 82, 86, 88, 91, 96, 102)


def measurements(scenario: Scenario) -> tuple[list[Hour], list[AirHour]]:
    weather, air = [], []
    for index, (cold, aqi) in enumerate(zip(FEELS, AQI, strict=True)):
        time = START + timedelta(hours=index)
        snow = scenario == "snow"
        if snow:
            cold, aqi = -11 + index % 4, 32 + index % 6
        elif scenario == "smog":
            aqi = 162 + index % 9
        weather.append(Hour(
            time_utc=time, temperature_c=cold + (5 if cold < 0 else 2),
            apparent_temperature_c=cold, relative_humidity_pct=94 if snow else 71,
            wind_speed_kmh=34 if snow else 14, visibility_m=250 if snow else 12000,
            precipitation_probability_pct=95 if snow else 5, weather_code=75 if snow else 2,
        ))
        air.append(AirHour(time_utc=time, us_aqi=aqi, pm2_5_ug_m3=round(
            aqi * 0.18 if aqi <= 50 else (9 + (aqi - 50) * 0.53 if aqi <= 150 else 75 + index % 9), 1
        ), pm10_ug_m3=aqi * 0.65))
    return weather, air


def forecast_for(scenario: Scenario):
    weather, air = measurements(scenario)
    return combine(START, *(Series(metadata=Source(**META, attribution=SOURCE), rows=rows)
                            for rows in (weather, air)))


def check_point(point: Coordinates) -> None:
    if (point.latitude, point.longitude) != (POINT.latitude, POINT.longitude):
        raise HTTPException(422, "Only the synthetic Toronto scenario is available.")


app = FastAPI(title="WinterGuard synthetic demo", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(LocalCors, origins=["http://127.0.0.1:5174", "http://localhost:5174"])


@app.get("/health")
def health():
    return HealthResponse(name=app.title, version=app.version)


@app.get("/api/v1/locations")
def locations(query: CityQuery):
    return LocationResults(results=[POINT] if query.casefold() in LABEL.casefold() else [])


@app.get("/api/v1/weather")
def weather(latitude: float, longitude: float, scenario: Scenario):
    check_point(Coordinates(latitude=latitude, longitude=longitude))
    return Forecast(**META, hourly=measurements(scenario)[0])


@app.get("/api/v1/air-quality")
def air_quality(latitude: float, longitude: float, scenario: Scenario):
    check_point(Coordinates(latitude=latitude, longitude=longitude))
    return AirForecast(**META, attribution=SOURCE, hourly=measurements(scenario)[1])


@app.get("/api/v1/forecast")
def forecast(latitude: float, longitude: float, scenario: Scenario):
    check_point(Coordinates(latitude=latitude, longitude=longitude))
    return forecast_for(scenario)


@app.post("/api/v1/current")
def current(request: CurrentRequest, scenario: Scenario):
    check_point(request)
    weather, air = measurements(scenario)
    source = EstimateSource(attribution=SOURCE, time_utc=START, retrieved_at_utc=START, timezone=ZONE)
    values = weather[0].model_dump(exclude={"time_utc", "precipitation_probability_pct", "weather_code"})
    return CurrentConditions(status="complete", weather=source, air_quality=source, **values,
                             us_aqi=air[0].us_aqi, us_aqi_category=aqi_category(air[0].us_aqi))


@app.post("/api/v1/plans")
def plans(request: PlanRequest, scenario: Scenario) -> PlanResponse:
    check_point(request)
    data = forecast_for(scenario)
    plan = plan_activity(data, activity=request.activity, duration_minutes=request.duration_minutes,
                         period=request.period, preferences=request.preferences, reference=START)
    return explain(request.model_copy(update={"location_label": LABEL}), data, plan)


@cache
def adapter():
    return Mangum(app, lifespan="off")


def handler(event, context):
    logging.disable(logging.CRITICAL)
    response = adapter()(event, context)
    response["headers"].update({"cache-control": "no-store", "x-winterguard-mode": "synthetic"})
    return response
