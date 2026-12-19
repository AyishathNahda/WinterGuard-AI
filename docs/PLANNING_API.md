# Personalised planning API

POST /api/v1/plans with Content-Type application/json. See the [exact OpenAPI contract](examples/plans.openapi.json), [request](examples/plan-request.json), [full recommendation](examples/plan-success.json) and [full no-window result](examples/plan-no-window.json). Both responses use the same request with different synthetic forecasts from tests/test_plans.py. Live forecasts will differ.

## Inputs

| Field | Accepted JSON |
| --- | --- |
| latitude, longitude | Required finite numbers in [-90, 90] and [-180, 180] |
| location_label | Optional null or trimmed string of 1 to 100 characters |
| activity | walking, outdoor_exercise, errands, commuting or other |
| duration_minutes | Integer 30, 60 or 120 |
| period | morning (06-12), afternoon (12-17), evening (17-22) or anytime |
| preferences | Optional array of air_quality, cold, wind and precipitation. Defaults to empty. Duplicates collapse and identifiers are sorted. |

Periods use the forecast location's local clock. Extra keys including timezone and reference time are rejected. A label is display text only. Coordinates go to the existing forecast providers and are omitted from responses. The backend does not retain the request or log its body. Avoid precise private locations in Swagger history, screenshots and proxy logs.

## Reading the response

- HTTP 200 recommended contains primary and up to two alternatives. HTTP 200 no_clearly_favourable_window contains a null primary, empty alternatives and a reason. Conflicting source zones give null timezone and insufficient evidence.
- HTTP 503 provider_unavailable means at least one required source failed. Check weather and air_quality for status, error_status (including provider timeout 504), matched_hours, attribution and retrieval time. No window is returned.
- HTTP 422 invalid input, 504 route timeout and 500 unexpected failure use a detail string. Validation errors omit input values.
- forecast_reference_utc anchors aggregation. reference_utc excludes activities already started after retrieval. Local timestamps carry UTC offsets. UTC may appear as Z. Each evidence row covers one full hour, even for 30 minutes. Precipitation probability belongs to the end boundary. Both weather codes are preserved.
- score blends personalised mean and peak. baseline_mean excludes preference adjustments. JSON scores are numbers converted after decimal ranking. Use the server order even if displayed scores tie. See [RiskShield](RISK_ENGINE.md) for thresholds and formulas.
- factors, preference_effect and comparison explain each window. Official US AQI categories describe forecast AQI values separately. Forecasts are model estimates and can change. Missing contextual measurements can leave a partial eligible result. Missing visibility or essential measurements prevent eligibility.
- available_count and expected_count describe the entire forecast. missing_counts counts absent values per measurement across 24 timestamps. exclusions is a sparse count by reason from the ranker. Past and out-of-period starts are skipped. safeguard_flags covers evaluated candidates, including rejected ones. Check individual evidence for the selected window. overlaps_previous identifies fallback alternatives.

## Windows verification

From the repository root in PowerShell, run

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 7580
```

In another PowerShell window from the repository root, run

```powershell
$uri = 'http://127.0.0.1:7580/api/v1/plans'
$body = Get-Content -Raw .\docs\examples\plan-request.json | ConvertFrom-Json
$body.preferences = @('air_quality', 'cold')
foreach ($city in @(
    @{name='Doha'; lat=25.29; lon=51.53},
    @{name='Bengaluru'; lat=12.97; lon=77.59},
    @{name='London'; lat=51.51; lon=-0.13},
    @{name='Helsinki'; lat=60.17; lon=24.94}
)) {
    $body.location_label = $city.name
    $body.latitude = $city.lat
    $body.longitude = $city.lon
    $plan = Invoke-RestMethod -Method Post -Uri $uri -ContentType application/json -Body ($body | ConvertTo-Json)
    $plan | Select-Object location_label, status, timezone, reason, explanation, primary
}
$plan | ConvertTo-Json -Depth 12
```

Open http://127.0.0.1:7580/docs and expand Activity planning. Choose POST /api/v1/plans, Try it out, paste the linked request JSON and select Execute. Inspect status, source retrieval times and evidence. Change duration_minutes to 45 to verify HTTP 422. Stop your local server with Ctrl+C.
