# WinterGuard AI · local AWS SAM demonstration

## What the viewer sees

A winter walk involves trade-offs. At 6 AM in this fictional Toronto example, it feels like −16 °C and US AQI is 121. Waiting until the afternoon helps. Someone who prioritises cleaner air may choose a colder time. In heavy snow the same planner declines to suggest a walk. These examples illustrate decisions, with no measured health outcomes or real-world safety guarantees.

The application uses the AWS SAM CLI open-source tool, Docker and the Python 3.13 Lambda runtime on the presenter's computer. The demo needs no AWS account, deployment, billing, authentication, cloud role or weather API key. Internet access is needed for first-time software, image and package downloads. Start Docker Desktop in Linux container mode before setup.

## First-time setup in Windows PowerShell

Use Python 3.13 x64, Node 22.17 or compatible, npm 10.9 and Docker Desktop. All commands begin in the repository root. Skip environment creation and package downloads when already prepared. SAM is isolated from the application environment. No changes to the global Python or system PATH are required.

```powershell
docker version
docker pull public.ecr.aws/lambda/python:3.13
py -3.13 -m venv backend\.venv
$py = (Resolve-Path backend\.venv\Scripts\python.exe).Path
& $py -m pip install -r backend/requirements-dev.txt
& $py -m pip install --no-deps --target .aws-sam/adapter mangum==0.22.0
& $py -m venv .aws-sam/samenv
.\.aws-sam\samenv\Scripts\python.exe -m pip install --only-binary=:all: aws-sam-cli==1.175.0
.\.aws-sam\samenv\Scripts\sam.exe --version
& $py infra/build_lambda.py
npm.cmd --prefix frontend ci --ignore-scripts
```

If Python is installed without the py launcher, use the full path to your Python 3.13 executable for the first venv command. Rebuild lambda.zip after backend changes. The preparer checks ZIP integrity and compares packaged Python and geography data with the checkout. Generated tools, archives and expanded code stay under ignored .aws-sam/. Keep a short checkout path on Windows.

## Every run

1. Start Docker Desktop. In terminal A, launch SAM in a separate PowerShell process so its environment changes remain local.

```powershell
powershell.exe -NoProfile -File .\infra\start-demo.ps1
```

The launcher strips inherited AWS environment variables, redirects configuration and credentials to unused paths, disables instance metadata and telemetry, and sets a local default Region for the emulator. It stages the existing ZIP and the separate demo handler. It then runs the equivalent of:

```powershell
.\.aws-sam\samenv\Scripts\sam.exe local start-api --template infra/template.local.yaml --host 127.0.0.1 --port 3000 --warm-containers EAGER --skip-pull-image
```

Use the launcher above for isolation. Wait for the container to be ready and the server to listen. The first invocation may take several seconds.

2. In terminal B, warm up the handler, confirm the response says synthetic demo, then start React.

```powershell
Invoke-RestMethod http://127.0.0.1:3000/health
npm.cmd --prefix frontend run demo
```

3. Open [the demo](http://127.0.0.1:5174/). Confirm the **Synthetic demo** banner and Toronto scenario selector. No Uvicorn process is needed. If the city picker appears, verify that the browser is on 5174. The live application can run separately on 5173. If a port is busy, identify its owner first. Stop both demo terminals with Ctrl+C when finished. Restart SAM after editing fixtures. Keep Docker running while recording.

## How the calculation runs

```mermaid
flowchart LR
  A[React demo on 5174] -->|/simulation| B[Vite loopback proxy]
  B -->|HTTP on 3000| C[SAM local HTTP API]
  C -->|Payload v2| D[Docker Lambda Python 3.13]
  D --> E[Mangum and demo FastAPI routes]
  F[Fixed synthetic hourly inputs] --> E
  E --> G[Existing combine and RiskShield engine]
  G --> H[Existing explanations and ranked windows]
  H --> A
```

Vite removes the simulation prefix. The local HTTP API forwards paths to demo_entry.handler. The handler exposes health, locations, current, weather, air-quality, forecast and plans. Only the Toronto point is accepted. Pass scenario=winter, snow or smog to environmental routes. The isolated FastAPI app registers no live provider handlers. Synthetic responses have X-WinterGuard-Mode: synthetic and Cache-Control: no-store. Demo clients reject missing markers. No user geolocation is requested. Never expose the development servers to the internet.

The replay begins at 06:00 Toronto time on 20 December 2026. The simulated snapshot uses the first sample. The validated weather and air series have 24 timestamps, producing 23 complete hourly intervals. Forecast times stay fixed across recordings. All three scenarios exercise the original [RiskShield rules](RISK_ENGINE.md), including timestamp alignment, ranking, alternatives, no-window reasoning and separate AQI categories. Only inputs are fixtures. Results in this table are observed test expectations.

| Scenario and selections | Outcome |
| --- | --- |
| Cold morning, clearing skies · Walking · 1 hour · Anytime · no preferences | 1–2 PM, feels like 5 °C, AQI 60, concern 13.75 |
| Same, select Air quality | 3–4 PM, feels like −3 °C, AQI 26, concern 16.31. The earlier 1 PM option now scores 17.63. |
| Heavy snow and low visibility | 250 m visibility and heavy snow exclude all windows |
| Persistent air pollution · clear preferences | AQI remains above 150. All windows are excluded regardless of preference. |

Compare scores within each preference profile. The 3 PM choice has lower concern than 1 PM under the same air preference. It is not a claim of reduced medical risk. Fictitious particulate and weather readings do not describe actual historical conditions. Real location search, automatic location and live Open-Meteo integration remain available separately via the [live SAM workflow](SAM_LIVE.md). Live-provider use for competition remains on hold. The production build check uses a placeholder origin and is unsuitable for recording.

## Verification in a third terminal

Run each test file as a separate process from backend. The final suite requires the SAM server above. The demo unit tests disallow DNS and external socket connections.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short
$env:PYTHONPATH = (Resolve-Path ../.aws-sam/adapter).Path
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short ../infra/test_lambda.py
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short ../infra/test_demo.py
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short ../infra/test_sam.py
Set-Location ../frontend
npm.cmd run typecheck
npm.cmd run lint
$env:VITE_API_BASE_URL = 'https://placeholder.execute-api.ap-south-1.amazonaws.com'
npm.cmd run build
Remove-Item Env:VITE_API_BASE_URL
```

For browser verification, use Network to inspect /simulation/api/v1/plans?scenario=winter. Check HTTP 200, the synthetic response header and corresponding POST in the SAM terminal. The results should change after selecting Air quality. Switch scenarios and confirm the old plan clears. A SAM terminal REPORT line describes a local invocation and does not establish cloud billing.

## Recording guide

[2 minute 45 second script and screen directions](DEMO_SCRIPT.md) · [Submission](SUBMISSION.md)

[Baseline screenshot](examples/sam-baseline.png) · [Personalised](examples/sam-recommendation.png) · [Heavy snow](examples/sam-no-window.png) · [Pollution](examples/sam-smog.png) · [Mobile](examples/sam-mobile.png)
