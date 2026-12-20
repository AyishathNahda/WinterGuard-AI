<div align="center">

# WinterGuard AI

**Find a better time for a winter walk, commute or workout.**

**[▶ Watch the WinterGuard AI demo on YouTube](https://youtu.be/MRmhv9quBUw)** · 2:56 · AWS SAM Local

React · TypeScript · FastAPI · Python 3.13 · AWS SAM Local · Docker

[Run locally](#run-locally) · [Architecture](#architecture) · [RiskShield](#riskshield) · [Test results](#verification)

</div>

The warmest hour can have the worst air quality. A walk that starts under clear skies might end in heavy snow. WinterGuard AI compares conditions across **the entire outing**, ranks times around your priorities and explains when it makes sense to wait.

> **Built for AWS Winter Hacks** · AWS SAM CLI runs the application locally in Docker without AWS credentials or cloud deployment. The reproducible demo uses synthetic measurements and a fixed clock. RiskShield computes every recommendation, alternative and exclusion on request.

## One walk, two priorities

On a simulated winter day in Toronto, the first choice for a one-hour walk is **1 PM**. Selecting **Air quality** moves the walk to **3 PM**. It feels colder then, but US AQI drops from 60 to 26. With heavy snow and visibility down to 250 m, no hour qualifies.

| Cleaner air takes priority | No favourable time found |
| :---: | :---: |
| [![Personalised 3 PM walking plan with alternatives](docs/examples/sam-recommendation.png)](docs/examples/sam-recommendation.png) | [![Heavy snow and poor visibility exclude all windows](docs/examples/sam-no-window.png)](docs/examples/sam-no-window.png) |

More synthetic examples · [First comparison](docs/examples/sam-baseline.png) · [Persistent pollution](docs/examples/sam-smog.png) · [Mobile layout](docs/examples/sam-mobile.png)

## What you can do

- **Choose a place** in live mode with permission-based location or manual city search. Device coordinates are rounded to two decimal places before transmission. An approximate city label can fall back to *Current location*.
- **Read current outdoor estimates** for temperature, feels-like temperature, humidity, wind, US AQI and visibility, with weather and air-quality timestamps.
- **Plan a walk, workout, errand, commute or other outdoor activity** for 30, 60 or 120 minutes. Choose morning, afternoon, evening or anytime in the forecast location’s time zone.
- **Compare trade-offs** with a primary time, up to two alternatives, environmental cautions and plain-language reasons. Missing evidence and unfavourable conditions can both prevent a recommendation.

## Architecture

```mermaid
flowchart TD
  L["React live · 5173"] -->|Vite /live| A["SAM Local HTTP API · 3001"]
  S["React synthetic · 5174"] -->|Vite /simulation| B["SAM Local HTTP API · 3000"]
  A -->|HTTP API v2| C
  B -->|HTTP API v2| D
  subgraph Runtime ["Docker · Python 3.13 Lambda runtime"]
    C[lambda_entry.handler] --> E[Mangum + live FastAPI routes]
    D[demo_entry.handler] --> F[Mangum + demo FastAPI routes]
    E --> G[Validated hourly forecast]
    F --> G
    G --> H[RiskShield · score, filter and rank]
    H --> I[Plan or exclusion with reasons]
  end
  J[Open-Meteo providers] --> E
  K[Synthetic measurements + fixed clock] --> F
```

The launchers run `sam local start-api`. SAM converts browser requests into HTTP API events and invokes the packaged Python handlers in Docker. Mangum passes each event to FastAPI. The response travels back through SAM to React. Separate templates, origins and response markers protect the boundary between modes. The demo registers no live provider routes and requests no device location.

[Architecture notes](docs/ARCHITECTURE.md) · [Planning API](docs/PLANNING_API.md) · [Live SAM](docs/SAM_LIVE.md) · [Synthetic SAM](docs/SAM_DEMO.md)

## RiskShield

RiskShield is WinterGuard’s deterministic algorithm for comparing winter activity windows. Preferences can raise concern for selected conditions. Independent safeguards keep a low average from hiding an unacceptable hour.

1. Align 24 hourly UTC timestamps into 23 supported intervals. Use starting measurements, precipitation probability for the hour ending at the next boundary and weather codes at both ends.
2. Normalise air quality **A**, apparent cold **C**, wind **W** and precipitation, visibility and weather **P** on a 0–100 concern scale. Let **D** be the sum of the selected terms including their baseline weights, counted once each.
3. Calculate each hourly score and combine all hours needed for the activity. A half-hour walk uses the entire hourly score. Two hours require contiguous evidence.

```text
Baseline B      = 0.30A + 0.30C + 0.20W + 0.20P
Personalised H  = B + 0.5D × (1 − B/100)
Window R        = 0.70 × mean(H) + 0.30 × max(H)
```

4. Require **R < 50** and **peak H < 65**, sufficient data and all safeguards. For example, US AQI ≥151 excludes every profile, and US AQI >100 excludes air-sensitive profiles. Missing visibility also blocks eligibility.
5. Rank by lowest concern, lowest peak, most complete evidence, lowest baseline and earliest UTC start. Prefer alternatives that do not overlap.

In the cleaner-air example, the 3 PM window scores **16.31** against **17.63** at 1 PM with the same preference. Lower is better within that comparison. These experimental points are separate from official AQI categories. They are neither illness probabilities nor safety guarantees. No machine learning is involved. [Full rules and worked examples](docs/RISK_ENGINE.md)

## Run locally

Use Windows PowerShell from the repository root, Docker Desktop in Linux container mode, Python 3.13 x64, Node.js 22.17 and npm 10.9. First install the isolated SAM CLI, dependencies and Lambda package using the [one-time setup commands](docs/SAM_DEMO.md#first-time-setup-in-windows-powershell). Initial downloads require internet access.

### Reproducible synthetic demo

Start Docker Desktop. In **terminal A**, launch the synthetic API.

```powershell
powershell.exe -NoProfile -File .\infra\start-demo.ps1
```

Once SAM is listening, check its status and start React in **terminal B**.

```powershell
Invoke-RestMethod http://127.0.0.1:3000/health
npm.cmd --prefix frontend run demo
```

Open [127.0.0.1:5174](http://127.0.0.1:5174/). Confirm **Synthetic demo**. Choose **Cold morning, clearing skies → Walking → 1 hour → Anytime → Generate my plan**. Repeat with **Air quality**, then try **Heavy snow and low visibility**. Stop each process with Ctrl+C.

### Default live application

In **terminal A**, launch the live API.

```powershell
powershell.exe -NoProfile -File .\infra\start-live.ps1
```

Once SAM is listening, check its status and start React in **terminal B**.

```powershell
Invoke-RestMethod http://127.0.0.1:3001/health
npm.cmd --prefix frontend run dev
```

Open [127.0.0.1:5173](http://127.0.0.1:5173/) and choose a city or allow location access. Use live data only for private development pending clarification of Open-Meteo’s terms for public use. Keep both servers on loopback.

## Verification

The local test run passed **357 tests** across five suites. Frontend typecheck, lint and the production compilation check also passed. The build uses a placeholder origin for verification only.

| Suite | Passed | Reproduce |
| --- | ---: | --- |
| Backend regression | 323 | [PowerShell commands](docs/SAM_DEMO.md#verification-in-a-third-terminal) |
| Lambda compatibility | 10 | [test_lambda.py](infra/test_lambda.py) |
| Isolated synthetic scenarios | 10 | [test_demo.py](infra/test_demo.py) |
| SAM HTTP integration | 8 | [test_sam.py](infra/test_sam.py) with port 3000 running |
| Live SAM integration | 6 | [Live checks](docs/SAM_LIVE.md) including an opt-in provider request |

[Browser verification](docs/SAM_DEMO.md#verification-in-a-third-terminal) · [Direct API development](docs/LOCAL_DEVELOPMENT.md)

## Limits and next steps

Forecasts are model estimates. Hourly data cannot resolve rapid street-level changes. Location coverage varies by language and neighbourhood, and approximate city names can be unavailable. [Geographical checks](docs/LOCATION_VERIFICATION.md) document the misses. The synthetic day illustrates behaviour without validating forecast accuracy or health outcomes.

Future work could evaluate threshold sensitivity across climates, test explanations with caregivers and expand multilingual locality coverage. Any hosted version would require a separate provider, privacy and infrastructure review.

## Credits

Live weather and geocoding via [Open-Meteo](https://open-meteo.com/), air-quality forecasts from [CAMS](https://atmosphere.copernicus.eu/) via Open-Meteo and locality data from [GeoNames](https://www.geonames.org/). WinterGuard normalises and combines the provider data.

[Third-party notices and licences](THIRD_PARTY_NOTICES.md) · [AI development disclosure](docs/AI_TOOL_DISCLOSURE.md)
