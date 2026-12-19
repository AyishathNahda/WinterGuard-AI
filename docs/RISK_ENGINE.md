# RiskShield environmental scoring

Checkpoint 3B · riskshield-v1-experimental · December 19, 2026

This deterministic prototype compares outdoor forecast conditions on a 0–100 concern scale. Higher means less favourable under the configured preferences. The score has no clinical interpretation and cannot establish safety. No official warning feed is integrated.

## Inputs and time

Call score_forecast(forecast, preferences) from app.riskshield with the validated EnvironmentalForecast returned by the 2D service. The function performs no network or disk I/O. It sorts the 24 boundary records in UTC, pairing adjacent records into 23 intervals. The last record is only an end boundary. There is no fabricated 25th timestamp. Duplicate instants invalidate the series, gaps invalidate affected pairs and a count other than 24 returns an empty report with an insufficient-data limitation. Unavailable providers or inconsistent source timezones suppress scoring. Existing forecast limitations are retained for a normal 24-record input.

Each IntervalScore retains start_utc and end_utc. For [t, t + 1 hour), use US AQI, apparent temperature, wind, visibility and instantaneous cloud or fog codes at t. Use precipitation probability and precipitation codes at t + 1 hour, because Open-Meteo assigns them to the preceding hour. Screen severe codes at both boundaries even if a code may reflect an earlier event. UTC duration is always 3,600 seconds. Preserve :30 UTC offsets, repeated local hours and date crossings. The standalone score_interval helper assumes its caller has checked provider metadata.

## Components and rationale

clip(x) = min(100, max(0, x)). All numerical mappings and decision thresholds below are experimental product choices. Change configuration in backend/app/riskshield/rules.py and bump VERSION with rule changes.

| Component | Input and normalization | Baseline weight |
|---|---|---:|
| A | clip(US AQI / 2) | 0.30 |
| C | clip(2.5 × (10 − apparent temperature in °C)) | 0.30 |
| W | clip(2.5 × (wind in km/h − 20)) | 0.20 |
| P | clip(max(end precipitation probability in %, applicable weather indicators, available visibility concern)) | 0.20 |

A reaches 100 at AQI 200. The raw AQI category remains available independently. PM2.5 and PM10 are contextual because the consolidated index already incorporates pollutant indices. Cold concern rises between 10 and −30 °C. Apparent temperature includes wind, humidity and solar influences, so ordinary temperature and humidity have no additional weights. Wind above 20 km/h models separate mechanical inconvenience, reaching 100 at 60 km/h. Residual physical overlap remains possible.

Visibility concern is clip(100 × (1 − visibility_m / 5000)). The maximum avoids summing related indicators of the same weather event. Probability does not measure precipitation intensity.

| Applicable codes | Concern |
|---|---:|
| Start 0–3 | 0 |
| Start 45 / 48 | 40 / 75 |
| End 51, 53, 55 | 30 |
| End 61, 80 | 40 |
| End 63, 81 | 60 |
| End 65, 82 | 85 |
| End 71, 77, 85 | 45 |
| End 73 | 65 |
| End 75, 86 | 90 |
| End 56, 57, 66, 67, 95, 96, 97, 99 | 100 |

## Personalisation and audit

Preferences are air_quality, cold, wind and precipitation. The last affects the whole weather component, including fog. The engine rejects unsupported preference names and deduplicates selections. It evaluates components in fixed order using decimal arithmetic. No normalized preference weights enter the calculation.

- For each concern xᵢ with weight bᵢ, the baseline contribution is pᵢ = bᵢ × xᵢ.
- B = 0.30A + 0.30C + 0.20W + 0.20P.
- D = sum of pᵢ for selected components.
- H = B + 0.5D(1 − B/100).
- Selected component i adds 0.5pᵢ(1 − B/100). Other adjustments are zero. Sum the unrounded totals to recover H.

Since 0 ≤ D ≤ B ≤ 100, B ≤ H ≤ 100. Every new preference adds a nonnegative amount. The remaining headroom limits saturation. Compare full precision values before rounding for display.

## Synthetic examples A–C

At the start use US AQI 80, apparent temperature 0 °C, wind 20 km/h, visibility 10,000 m and code 2. At the end use precipitation probability 30% and code 2. Remaining context is available. A = 40, C = 25, W = 0 and P = 30. Baseline contributions are 12, 7.5, 0 and 6. B = 25.5 and the adjustment factor is 0.5 × 0.745 = 0.3725.

| Selection | D | Adjustment | H |
|---|---:|---:|---:|
| A · General | 0 | 0 | 25.5 |
| B · Air quality | 12 | 4.47 | 29.97 |
| C · Cold | 7.5 | 2.79375 | 28.29375 |
| Air quality and cold | 19.5 | 7.26375 | 32.76375 |

## Evidence and independent safeguards

AirNow defines US AQI bands of 0–50 Good, 51–100 Moderate, 101–150 Unhealthy for Sensitive Groups, 151–200 Unhealthy, 201–300 Very Unhealthy and 301+ Hazardous. For fractional inputs we compare against the upper endpoints without rounding. This is an implementation convention for forecast values. Official labels remain independent of the experimental score.

The following product rules prevent passing the interval safeguards, regardless of weighted score.

- US AQI greater than 100 with air_quality selected, or at least 151 for every profile.
- Apparent temperature at or below −20 °C, wind at or above 50 km/h, visibility below 500 m or unknown visibility.
- Either boundary has depositing rime fog (48), freezing precipitation (56, 57, 66, 67), heavy rain or violent showers (65, 82), heavy snow (75, 86) or thunderstorms (95, 96, 97, 99).

An insufficient_data result has no numeric score. Missing start AQI, apparent temperature or wind, missing end precipitation probability, or either missing or unsupported code triggers this outcome. Known safeguards are collected first. Invalid physical values rejected by the underlying Pydantic schema are validation errors. No missing field is imputed or reweighted.

Missing visibility permits a partial numeric score using the remaining indicators but blocks eligibility. Missing contextual temperature, humidity or particulate concentrations produces a labelled partial result without a separate exclusion. A complete score can still be blocked. passes_safeguards is only a prerequisite for future planning. No window selection, recommendations or ranking exist here.

## Sources and limitations

- [EPA AirNow categories](https://www.airnow.gov/aqi/aqi-basics/) define official AQI labels only.
- [Open-Meteo weather variables and code definitions](https://open-meteo.com/en/docs) describe timing and apparent temperature.
- [Open-Meteo air quality](https://open-meteo.com/en/docs/air-quality-api) uses CAMS ENSEMBLE and CAMS Global data. See [credits and transformations](../THIRD_PARTY_NOTICES.md).
- [Met Office Beaufort scale](https://weather.metoffice.gov.uk/guides/coast-and-sea/beaufort-scale) provides wind context only.

Hourly model estimates may miss rapid changes and local variations. The starting sample approximates instantaneous conditions during the interval. No gust, pavement ice, indoor exposure, clothing, UV or excessive heat model is included. The rules are uncalibrated and cannot establish personal health outcomes. Data coverage does not establish accuracy. Consult official local advisories independently.

## Local checks

From backend in PowerShell run

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_riskshield.py -q -W error
.\.venv\Scripts\python.exe -m pytest -q -W error
```
