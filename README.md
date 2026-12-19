# WinterGuard AI

Proactive Winter Health & Safety Intelligence

React supports permission-based location, city search, current outdoor estimates and local activity choices. The backend health check remains available for internal testing. FastAPI combines hourly weather and air-quality forecasts and ranks outdoor activity windows using RiskShield. See the [planning API](docs/PLANNING_API.md) for the request, full responses and PowerShell checks. Select an activity, duration, preferred time and optional preferences, then choose Generate my plan. Cloud deployment is pending.

## Local verification

Tested toolchain on Windows with Node 22.17.0 and npm 10.9.2. From the repository root in PowerShell run

```powershell
Set-Location frontend
npm.cmd ci --ignore-scripts
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open http://127.0.0.1:5173/ and check for the WinterGuard AI heading, development label and teal left border. Stop Vite with Ctrl+C. No environment variables or credentials are needed. Keep package-lock.json with package.json.

See the [plan](docs/PROJECT_PLAN.md), [progress](docs/PROGRESS.md), [AI disclosure](docs/AI_TOOL_DISCLOSURE.md) and [third-party notices](THIRD_PARTY_NOTICES.md).


## Checkpoint 1B backend

Use 64-bit Python 3.13 (tested with 3.13.17). From the project root in Windows PowerShell, create the local environment once if it does not already exist.

```powershell
Set-Location backend
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For later sessions start with Set-Location backend, activate and run Uvicorn. If activation is restricted, use .\.venv\Scripts\python.exe in place of python for each command. Stop with Ctrl+C and run deactivate if activated.

In a second PowerShell window run

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Start-Process http://127.0.0.1:8000/docs
```

Expect name WinterGuard AI, version 0.1.0 and status ok. Expand GET /health in Swagger UI and choose Try it out then Execute. The interface uses external Swagger assets. The schema is at /openapi.json.

Settings default to loopback frontend origins on port 5173. From backend, optionally copy ../.env.example to .env and set WG_FRONTEND_PORT to 5173. Process environment variables take precedence. Restart after changes. CORS permits GET on read routes and POST on current and planning routes without credentials. Health reports process availability only.

## Local connectivity

Run the backend and frontend in separate PowerShell windows using the commands above. Vite binds to 127.0.0.1 on port 5173 and fails if the port is occupied. Remove any old WG_FRONTEND_PORT override or set it to 5173 before starting FastAPI.

The API defaults to http://127.0.0.1:8000. To override it, run Copy-Item .env.example .env.local from frontend if no local file exists. Edit VITE_API_BASE_URL and restart Vite. This value is public in the browser bundle. Never put credentials in VITE_ variables.

Open http://127.0.0.1:5173/ and choose a city or use current location. Check the weather and air-quality timestamps separately. For internal diagnostics use GET /health directly. See [architecture](docs/ARCHITECTURE.md).

## Manual city lookup · 2A

Restart Uvicorn to load the new endpoint. Use public city names only. Searches are sent to Open-Meteo and may appear in access logs. Avoid private information. In PowerShell run

```powershell
$base = 'http://127.0.0.1:8000/api/v1/locations'
foreach ($city in 'Bangalore','New Delhi','London','Springfield') {
    $query = [uri]::EscapeDataString($city)
    (Invoke-RestMethod "$base`?query=$query").results | Format-Table id,name,region,country,country_code,latitude,longitude,timezone
}
```

GET /api/v1/locations?query=Bangalore accepts 2–80 trimmed characters with a letter and no digits. The results array holds up to ten choices. Optional metadata may be null. No match returns HTTP 200 with an empty array. Expect 422 for invalid input, 429 for throttling, 502 for invalid or rejected provider responses, 503 for unavailability and 504 for timeouts. The backend tests use synthetic responses. The commands above use live data.

Location search by [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api) using [GeoNames](https://www.geonames.org/) data. See [notices](THIRD_PARTY_NOTICES.md) for attribution and transformations. The location picker supports permission-based browser location and manual search.

## Outdoor weather · 2B

Restart Uvicorn after installing requirements-dev.txt in the backend virtual environment. Run the following PowerShell commands in another terminal using public city coordinates.

```powershell
$url = 'http://127.0.0.1:8000/api/v1/weather?latitude=12.97&longitude=77.59'
$forecast = Invoke-RestMethod $url
$forecast | Select-Object source,source_url,kind,timezone,retrieved_at_utc
$forecast.hourly.Count
$forecast.hourly | Select-Object -First 2
$forecast.hourly | Select-Object -Last 1
```

GET /api/v1/weather accepts numeric latitude from −90 to 90 and longitude from −180 to 180. No name or ID is needed. Use public coordinates for manual tests. URLs can persist in browser history and proxy logs. The provider receives the supplied coordinates.

Expect 24 consecutive UTC records beginning at the first hourly provider timestamp at or after retrieval. These are model forecasts. Retrieval time records when the backend obtained the data. Use the IANA timezone to display local dates. Each record includes time_utc, temperature_c and apparent_temperature_c (°C), relative_humidity_pct and precipitation_probability_pct (%), wind_speed_kmh (km/h), visibility_m (metres) and weather_code (WMO code). Null means unknown. See [architecture](docs/ARCHITECTURE.md) for failure handling.

Weather data from [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), normalized and filtered by WinterGuard AI.

## Outdoor air quality · 2C

Restart Uvicorn and request GET /api/v1/air-quality with latitude (−90 to 90) and longitude (−180 to 180). Use public city coordinates for manual checks.

```powershell
$air = Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/air-quality?latitude=25.29&longitude=51.53'
$air | Select-Object source,attribution,timezone,retrieved_at_utc,kind,aqi_standard,particulate_unit
$air.hourly.Count
$air.hourly | Select-Object -First 3
```

Expect 24 consecutive upcoming hourly timestamps in UTC. Each record has time_utc, us_aqi (US index points), pm2_5_ug_m3 and pm10_ug_m3 (μg/m³). The standard is US AQI in all countries. Null means unavailable. These are outdoor model forecasts. Current estimates use a separate POST endpoint. See the combined endpoint below. GET URLs may persist in browser history or proxy logs.

Air quality forecasts by [CAMS ENSEMBLE and CAMS Global](https://atmosphere.copernicus.eu/) via [Open-Meteo](https://open-meteo.com/en/docs/air-quality-api). See [attribution and processing](THIRD_PARTY_NOTICES.md).

## Combined forecast · 2D

Restart the project backend after checking that the intended port is free. An older server can continue to serve a stale OpenAPI schema. From the repository root run in PowerShell

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use another terminal and public Doha city coordinates.

```powershell
$f = Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/forecast?latitude=25.29&longitude=51.53'
$f | Select-Object reference_utc,timezone,completeness,complete_hours,available_count,expected_count
$f.weather
$f.air_quality
$f.units
$f.limitations
$f.hourly.Count
$f.hourly | Select-Object -First 1
```

GET /api/v1/forecast requires latitude (−90 to 90) and longitude (−180 to 180) only. Read completeness and both provider statuses even on HTTP 200. A response can have 24 timestamps with missing values. The 10 fields per hour use the weather and air-quality units above. Null means unknown. HTTP 422 indicates invalid coordinates. HTTP 503 returns the same metadata with no hours when neither source supplies a usable series. Separate routes handle current estimates and planning. See [architecture](docs/ARCHITECTURE.md) and [credits](THIRD_PARTY_NOTICES.md).

## Current outdoor estimates · 4B

Run both servers using the local instructions above. In PowerShell test a public city centre with

```powershell
$point = @{ latitude = 25.29; longitude = 51.53 } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/current -Method Post -ContentType application/json -Body $point | ConvertTo-Json -Depth 5
```

POST /api/v1/current accepts only numeric latitude [-90,90] and longitude [-180,180]. The response has kind current_estimate, status, weather and air_quality metadata (attribution, time_utc, retrieved_at_utc, timezone, error_status), temperature_c, apparent_temperature_c, relative_humidity_pct, wind_speed_kmh, visibility_m, us_aqi and us_aqi_category. Null means unavailable. HTTP 200 covers complete and partial results. HTTP 503 returns unavailable when all measurements are missing. Invalid input returns 422 with a generic detail. Responses use no-store.

Use HTTPS outside local development. If browser permission is already granted, opening the page can request one position. Otherwise use the explicit action or search for a city. Refresh reuses the rounded location. Select Use current location again to request another position. No account, stored location or continuous tracking. Weather and air quality are model estimates, not station observations. Plan generation uses a separate forecast request.

## Generating a plan · 4C

Open the local frontend with FastAPI running. Select a city or grant location permission. Choose activity, duration, preferred time and optional environmental preferences, then select Generate my plan. The RiskShield outlook shows local forecast times, concern points, other eligible times, evidence and limitations. A valid forecast may have no clearly favourable window. Changes to the planner or location clear the previous outcome. Current conditions can be refreshed independently.

Manual city labels come from the location search. For automatic detection, a [GeoNames](https://www.geonames.org/) city index checks the rounded position in the browser. Near indicates a nearby city centre within approximately 10 km. This is an estimate. Larger cities can be preferred within that radius. No municipal boundaries are inferred. Ambiguous countries, uncovered areas and unavailable data fall back to Current location. See [notices](THIRD_PARTY_NOTICES.md).

## Global place search and forecast results · 4D

Try a city, a district followed by its city, or a place with country name or code. For example, search for London, Canada or Bondi, Sydney. Check the country and region before choosing a result. An approximate city alternative uses the selected city centre. It does not identify an unavailable district. Use current location for conditions around your own rounded position. No address or continuous location tracking is needed.

The initial comparison uses the forecast location's time zone. For hourly contributions, safeguards and exclusion counts, see the [technical documentation](docs/PLANNING_API.md). A no-window result can mean unfavourable conditions, missing data or no suitable time left. See [the geographic verification report](docs/LOCATION_VERIFICATION.md) for actual tested coverage.

Both backend/app/countries.json and backend/app/city_names.json must be packaged alongside the Python code. The frontend build includes public/localities.json. These are public geography files and contain no user requests.
