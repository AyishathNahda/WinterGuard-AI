# WinterGuard AI

Proactive Winter Health & Safety Intelligence

The React development screen checks the FastAPI health endpoint. The planned product will compare outdoor activity windows using winter forecasts and environmental preferences. No forecast, medical guidance, scoring or cloud integration is available yet.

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

Settings default to loopback frontend origins on port 5173. From backend, optionally copy ../.env.example to .env and set WG_FRONTEND_PORT to 5173. Process environment variables take precedence. Restart after changes. CORS allows GET without credentials. Health reports process availability only.

## Checkpoint 1C connectivity

Run the backend and frontend in separate PowerShell windows using the commands above. Vite binds to 127.0.0.1 on port 5173 and fails if the port is occupied. Remove any old WG_FRONTEND_PORT override or set it to 5173 before starting FastAPI.

The API defaults to http://127.0.0.1:8000. To override it, run Copy-Item .env.example .env.local from frontend if no local file exists. Edit VITE_API_BASE_URL and restart Vite. This value is public in the browser bundle. Never put credentials in VITE_ variables.

Open http://127.0.0.1:5173/ and confirm Connected with the service name and version. Stop Uvicorn with Ctrl+C, select Check again and confirm Disconnected. Restart Uvicorn and select Retry to recover. Checks run on mount and on demand. See [architecture](docs/ARCHITECTURE.md).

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

Location search by [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api) using [GeoNames](https://www.geonames.org/) data. See [notices](THIRD_PARTY_NOTICES.md) for attribution and transformations. The future 4B planner will prioritize permission-based one-time browser location and keep manual search available. No location UI or outdoor forecast exists yet.
