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

Missing visibility permits a partial numeric score using the remaining indicators but blocks eligibility. Missing contextual temperature, humidity or particulate concentrations produces a labelled partial result without a separate exclusion. A complete score can still be blocked. passes_safeguards is only a prerequisite for planning. The separate 3C ranking layer applies window rules after this check.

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

## Checkpoint 3C · Activity-window evaluation

The local Python entry point app.riskshield.ranking.plan_activity accepts an EnvironmentalForecast, activity, duration_minutes, period, an explicitly supplied timezone-aware reference datetime and optional preferences. It calls the unchanged score_forecast once. rank_intervals also accepts an existing ScoreReport and IANA timezone. No HTTP calls, implicit clock, provider requests or persistent state are involved.

Supported activities are walking, outdoor_exercise, errands, commuting and other. They are carried forward for later explanations without numerical multipliers. Preference identifiers and component policies remain those of 3B.

### Candidate selection

- Only real UTC interval starts at or after the reference qualify. A start equal to the reference is allowed. A naive reference or unsupported request value raises ValueError.
- A 30-minute activity uses the full score of one hourly interval and ends after 30 elapsed minutes. It creates no extra starts. A 60-minute activity needs one hour. A 120-minute activity needs two consecutive one-hour scores. A full 23-interval report gives at most 23, 23 and 22 candidates respectively.
- Compute duration in UTC. For named periods check every occupied minute in the location zone on the same date. Provider boundaries are minute-aligned. Morning is [06:00, 12:00), afternoon [12:00, 17:00), evening [17:00, 22:00). Ending exactly at a period boundary is allowed. Anytime also permits crossing midnight. UTC keys distinguish repeated local times and preserve elapsed duration through clock changes.
- Reject missing essential evidence, noncontiguous hours and every failed 3B safeguard. In particular missing visibility blocks eligibility despite a partial score. US AQI above 100 blocks the air-quality preference and 151 or higher blocks every profile.
- Compute R = 0.70 × mean(H) + 0.30 × max(H) in Decimal arithmetic with 70 digits of working precision. Require R < 50 and max(H) < 65. Never round before comparing.

### Ordering and results

Sort eligible windows by ascending R, peak, count of interval limitations (missing contextual measurements among otherwise eligible intervals), mean baseline and UTC start. Choose the first window, then up to two remaining candidates disjoint from all prior selections. Touching endpoints do not overlap. If places remain, fill from deferred overlapping candidates in original rank order and mark overlaps_previous true. This greedy policy preserves the primary choice. It does not optimize a joint schedule.

A Plan includes UTC start/end and supporting IntervalScore records for each returned window, the location zone, reference, activity, duration, period, limitations, exclusion counts and encountered safeguard flags. Flags summarize evaluated candidates and may concern an excluded alternative. The primary and alternatives contain eligible windows only.

If nothing qualifies, status is no_clearly_favourable_window, primary is None and alternatives is empty. The main reason is the most frequent rejection class, with ties resolved in this order: insufficient_forecast_evidence, independent_safeguard, elevated_environmental_concern. Missing/ambiguous forecast data and inadequate remaining duration are evidence issues. If no valid start fits the selected time range, report no_valid_window_in_period. Counts diagnose rejections and do not express probabilities.

For n hourly starts and bounded durations, indexing and candidate evaluation take O(n) time with at most 120 local minute checks per start. Sorting costs O(n log n). Selecting three options uses O(n) time. Space is O(n).

### Reproducible synthetic examples

- D. UTC walking for 60 minutes. 10:00 has US AQI 120 and apparent temperature 10 °C. 14:00 has US AQI 40 and apparent temperature −10 °C. Both have wind 20 km/h and precipitation probability 10%. General ranks 10:00 (20) before 14:00 (23). Cold ranks 10:00 (20) before 14:00 (28.775). Air quality selects only 14:00 (25.31). Both preferences select only 14:00 (31.085). The approved 3B AQI rule excludes 10:00 when air quality is selected.
- With AQI 100 at 10:00 and an apparent temperature of −5 °C at 14:00, both windows qualify. General prefers 10:00 (17 versus 19.25). Air quality prefers 14:00 (21.6725 versus 23.225).
- E. Hourly concerns 10 and 65 yield mean 37.5 and R 45.75. The peak excludes that pair. Two consecutive scores of 40 qualify with R 40.
- F. Missing essential US AQI produces insufficient_forecast_evidence.
- G. Separate hours with AQI 180, apparent temperature −24 °C and wind 55 km/h produce three independent safeguard exclusions. No window is returned.

From backend run .\.venv\Scripts\python.exe -m pytest tests/test_ranking.py -q -W error. Fixtures are synthetic. No recommendations have been validated as medical or safety advice.

## 3D explanations

The [planning response](PLANNING_API.md) exposes the rules version and the original ranking evidence. For each hour, the largest total component is highlighted (first in rule order on ties). Each selected adjustment is shown separately. Component totals sum to hourly personalised concern. Two-hour recommendations use the existing mean and peak blend, so adding two hours of points does not give the window score. Alternative comparisons identify the first differing ranking criterion. The overlap flag captures the selection policy.

In the synthetic example, 10:00 local has AQI 100 and baseline 17. Noon has AQI 40 and baseline 19.25. Selecting air quality adds 6.225 and 2.4225 points respectively. Noon wins 21.6725 to 23.225. With AQI 180 throughout, every candidate trips the universal AQI safeguard. These are experimental comparisons of forecast conditions. They provide no safety assurance.
