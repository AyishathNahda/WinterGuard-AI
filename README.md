# WinterGuard AI

Proactive Winter Health & Safety Intelligence

Checkpoint 1A introduces a static React development screen. The planned product will compare outdoor activity windows using winter forecasts and environmental preferences. No forecast, medical guidance, scoring or cloud integration is available yet.

## Local verification

Tested toolchain on Windows with Node 22.17.0 and npm 10.9.2. From the repository root in PowerShell run

```powershell
Set-Location frontend
npm.cmd ci --ignore-scripts
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --port 5181 --strictPort
```

Open http://127.0.0.1:5181/ and check for the WinterGuard AI heading, development label and teal left border. Stop Vite with Ctrl+C. No environment variables or credentials are needed. Keep package-lock.json with package.json.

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

Settings default to loopback frontend origins on port 5181. From backend, optionally copy ../.env.example to .env and set WG_FRONTEND_PORT to 5173 or 5181. Process environment variables take precedence. Restart after changes. CORS allows GET without credentials. Health reports process availability only.
