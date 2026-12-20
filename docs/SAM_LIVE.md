# 5C.1 · Live development through AWS SAM Local

The default application shows the original winter illustration, location selector and activity planner. The local demo is a separate choice. Both can run simultaneously. Use separate PowerShell terminals for each running process. Stop a process using Ctrl+C in its terminal.

| Mode | SAM launcher | Vite command | Browser | API |
| --- | --- | --- | --- | --- |
| Live, private development | powershell.exe -NoProfile -File .\infra\start-live.ps1 | npm.cmd --prefix frontend run dev | http://127.0.0.1:5173 | http://127.0.0.1:3001/health |
| Fictional Toronto, competition recording | powershell.exe -NoProfile -File .\infra\start-demo.ps1 | npm.cmd --prefix frontend run demo | http://127.0.0.1:5174 | http://127.0.0.1:3000/health |

Follow the shared [first-time setup](SAM_DEMO.md#first-time-setup-in-windows-powershell) to install dependencies, prepare the Docker image and build the Linux ZIP. If you have a ZIP from 5C, rebuild it before using the live mode. Repeat after backend changes, then restart the live SAM process.

```powershell
.\backend\.venv\Scripts\python.exe infra/build_lambda.py
```

## Live path

```mermaid
flowchart LR
  A[React 5173] -->|/live| B[Vite loopback proxy]
  B --> C[SAM HTTP API 3001]
  C --> D[Docker Python 3.13 Lambda]
  D --> E[Mangum and original FastAPI app]
  E --> F[Open-Meteo geocoding, weather and air quality]
  F --> G[Validated forecast and RiskShield]
  G --> A
```

The Vite proxy removes /live. The SAM template mounts the packaged Linux ZIP and invokes lambda_entry.handler with an HTTP API v2 event. AWS_SAM_LOCAL lets the handler use the existing restricted local CORS configuration. Hosted execution still requires WG_FRONTEND_ORIGIN. No cloud account or credentials are required. The launcher strips inherited AWS settings from the child process and masks query strings from the SAM console output. Do not enable debug logs or share raw network captures.

The live browser expects the response marker X-WinterGuard-Mode: live, while the demo expects synthetic. The live handler rejects scenario requests before any provider call. The demo requires one of the predefined scenarios and uses a different entry point. Neither interface silently falls back to the other. The separate dev:direct command retains the original Uvicorn workflow on 8000 for development. VITE_API_BASE_URL applies to that workflow and the production build. It cannot redirect either SAM mode.

Manual search sends a city name. Automatic detection uses a browser permission check and rounded coordinates. A local city index provides the optional approximate name. Coordinates go to the backend in POST bodies and the existing providers receive rounded coordinates. This reduces precision without anonymising locations. Use public city centres in tests. Real forecasts change, availability varies, location names are approximate, and the external provider may throttle or return incomplete data. Verify weather and air timestamps separately. If a cold start delays the first request, warm up the health endpoint before opening the frontend.

## Verification

From the repository root, with both SAM APIs running:

```powershell
Invoke-RestMethod http://127.0.0.1:3001/health
Invoke-RestMethod http://127.0.0.1:3000/health
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short ../infra/test_sam.py
# Explicit opt-in for the public London provider smoke test
$env:WG_TEST_LIVE = '1'
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short ../infra/test_sam_live.py
Remove-Item Env:WG_TEST_LIVE
```

The live suite checks health, CORS isolation, private validation errors, rejection of replay requests and a real-provider journey. Without opt-in the final external test is skipped. The remaining [regression and frontend commands](SAM_DEMO.md#verification-in-a-third-terminal) run separately.

1. Visit 5173. Confirm there is a city selector and no simulation banner. Search London, United Kingdom, select Walking, 1 hour and Air quality, then generate a plan. A valid exclusion can replace a recommendation as the weather changes.
2. Check the browser Network tab for /live/api/v1/locations, /current and /plans with the live marker. Confirm lambda_entry.handler and corresponding requests in the SAM terminal.
3. With location permission granted, reload to verify automatic detection. With permission denied, use manual search. Automated browser verification used an overridden Paris city-centre position, never an actual device position.
4. Visit 5174 for the [recording workflow](SAM_DEMO.md). Confirm that only this mode shows the synthetic banner and Toronto scenario selector. Use only this mode for the competition until provider eligibility is resolved.

Live screenshots are retained locally outside the public submission. No AWS resources are provisioned by either launcher.
