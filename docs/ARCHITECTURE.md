# WinterGuard AI architecture

The final application uses [live SAM Local](SAM_LIVE.md) by default. The [synthetic demonstration](SAM_DEMO.md) runs separately. See the [system diagram](../README.md#architecture). The sections below trace the underlying services and their development. Direct Uvicorn diagnostics are optional.

## 2A manual location lookup

GET /api/v1/locations validates the city query. The service accepts a Geocoder protocol. The FastAPI dependency supplies an OpenMeteo adapter with a request-scoped asynchronous HTTPX client. The provider uses encoded parameters, a three-second per-operation timeout and one retry after 200 ms on network failures, timeouts or upstream 5xx. The service call has an eight-second overall deadline including alias requests. Rate limits are returned without retry.

Open-Meteo admin1 becomes region. Empty provider results, including timing-only objects, return an empty list. Invalid rows fail the batch. IDs are deduplicated and at most ten choices are returned. For the exact unqualified query Bangalore, also search Bengaluru. This is a spelling expansion, not an automatic selection. Both requests must succeed.

## Direct location path

Coordinates validates finite numeric latitude and longitude independently of Location, which adds manual search metadata. Weather, air quality and plan requests accept coordinates without a name or ID. Resolve timezone from forecast metadata when unavailable. No reverse geocoding dependency.

In 4B the browser can obtain a single position with permission over HTTPS, reduce precision before transmission and discard the raw fix. Use request bodies for personal coordinates and exclude bodies, query strings and precise locations from application and infrastructure logs. Avoid storing fixes. Use Current location as the label. Manual search remains available for other places or when detection fails. Both paths will feed automatic outdoor forecast retrieval. The overview requests current estimates only.

## Outdoor weather pipeline · 2B

GET /api/v1/weather validates both numeric query fields with FastAPI and Coordinates. An injected OpenMeteoWeather instance implements the WeatherProvider protocol. The service requires no geocoding search, city metadata or database.

The asynchronous provider requests https://api.open-meteo.com/v1/forecast with latitude, longitude, timezone=auto, timeformat=unixtime, forecast_hours=27, temperature_unit=celsius, wind_speed_unit=kmh and seven hourly fields.

| Open-Meteo variable | API field | Unit |
|---|---|---|
| temperature_2m | temperature_c | °C |
| apparent_temperature | apparent_temperature_c | °C |
| relative_humidity_2m | relative_humidity_pct | % |
| wind_speed_10m | wind_speed_kmh | km/h |
| precipitation_probability | precipitation_probability_pct | % |
| visibility | visibility_m | m |
| weather_code | weather_code | WMO code |

The adapter checks units, equal array lengths and numeric bounds, maps Unix seconds to UTC and preserves nulls. Absent visibility or code columns become null throughout. Missing required columns fail validation. The service validates the zone with ZoneInfo, checks consecutive 3600-second spacing, discards started hours and requires 24 timestamps with the first less than an hour ahead. retrieved_at_utc is backend retrieval time, distinct from forecast validity and model initialization. Local display must use the IANA zone at each instant. In India a local whole hour can be at minute 30 UTC. In 2D align by timestamps and check offsets before combining sources.

HTTPX transport is shared with geocoding. Three-second operation timeout, one retry after 200 ms for network errors, timeouts or 5xx, eight-second overall deadline. Errors include 422 invalid coordinates, 429 throttled without retry, 502 rejected or invalid data, 503 unavailable and 504 timeout. Uvicorn access log filtering strips query strings and HTTPX/HTTP Core log levels suppress URL-bearing informational traces. Successful weather responses request no storage. Avoid private coordinates in URLs and audit proxy logging before deployment.

Current conditions would require separate current fields, interval metadata, validation and labeling. They are model estimates and are deferred. No air quality, scoring, aggregation or dashboard is included.

## Standalone air quality · 2C

GET /api/v1/air-quality accepts the same direct numeric coordinates as weather. FastAPI validates bounds, constructs Coordinates and injects an AirProvider. The OpenMeteoAir adapter calls https://air-quality-api.open-meteo.com/v1/air-quality via shared asynchronous HTTPX transport with hourly=us_aqi,pm2_5,pm10, forecast_hours=27, timezone=auto and timeformat=unixtime.

The adapter verifies USAQI for the consolidated US index and μg/m³ for both particle concentrations. Each row retains the exact Unix instant as UTC. All measurements are nullable, finite and nonnegative when present. Missing PM10 columns yield null values. Missing US AQI or PM2.5 columns, inconsistent lengths, invalid units, missing or nonconsecutive timestamps and invalid zones fail validation. No imputation or risk calculation occurs.

The service verifies the IANA timezone, skips started timestamps and requires 24 consecutive upcoming records. The first must be less than an hour away. Metadata includes provider, source URL, attribution, standard, particulate unit, forecast kind and backend retrieval time. Preserve the distinction between retrieval time and forecast validity. A future dashboard must fetch and label current conditions separately.

The shared transport retries network failures, timeouts and 5xx once after 200 ms, with a three-second operation timeout and an eight-second overall deadline. HTTP errors include 422 invalid coordinates, 429 throttling without retry, 502 invalid or rejected provider response, 503 unavailable and 504 timeout. Existing query redaction and HTTP client logging restrictions apply. Successful responses request no storage.

### Timing evidence for 2D

On December 18, 2026 the air and weather timestamp sets shared 24 exact UTC instants in each of four live city checks. Both India cities used :30 UTC, Doha and London :00 UTC. Future requests can straddle a boundary or have different coverage. Compare exact timestamp keys, never round or pair by index. Preserve missingness and independent retrieval metadata. Aggregation is described below.

## Combined environmental forecast · 2D

The /api/v1/forecast route injects both existing providers and validates direct coordinates. forecast_service.aggregate captures one UTC reference before launching both service retrievals. Each service validates its own raw rows and zone and records its own retrieval time before standalone filtering. No loopback requests occur. The standalone endpoints retain their own strict windows.

asyncio.wait gives both tasks one eight-second budget. The shared transport retains its three-second operation timeouts and one bounded retry for transient failures. On deadline, unfinished jobs are cancelled and drained with gather before closing clients. ProviderError becomes per-source metadata. Unexpected programming exceptions propagate. Parent cancellation also cancels and drains both jobs. A cancelled coroutine differs from a client disconnect, which may not cancel the server handler.

### Horizon and coverage

environment.combine takes typed data and a reference, independent of HTTP. It indexes each series by exact UTC instant. Duplicates, inconsistent hourly cadence within a source or no overlap with the next 24 hours invalidate that source. Whole-hour gaps are retained as missing observations. Use weather's cadence when available, otherwise air quality's. For anchor t and reference r, start = r + ((t − r) modulo one hour). This yields the first grid timestamp at or after r. Look up start plus 0 through 23 hours. Never round input times, interpolate or use array positions. A source on a different minute offset can have zero matches even if reachable. Local DST skips and repeated times never change the UTC keys. If valid zones disagree retain both, flag partial coverage and use the weather zone provisionally.

For n weather records, m air records and h output slots, expected time and space are O(n + m + h), with h = 24 and ten fields per slot. available_count includes zero and excludes null. All ten fields, including optional ones, count toward completeness. Per hour, ten present means complete, one through nine partial, none insufficient. At forecast level 240 fields and consistent zones mean complete, zero fields insufficient, otherwise partial. This metric describes coverage only. RiskShield determines required inputs independently. Provider matched_hours counts timestamp matches even when a value is null.

One unavailable source leaves the other intact with HTTP 200 and explicit limitations. Both unavailable yield HTTP 503, empty hourly, null timezone and source error statuses. Successful retrievals retain source metadata. No application cache or persistent coordinate storage. Each call contacts both upstream services. Existing query-log protections apply. GET URLs can persist outside the application.

### Current estimates

Current estimates use provider current fields with their own validation and valid times. Keep current estimates separate from hourly records, with per-source retrieval metadata, model attribution and an unavailable state. Never promote the first future record to current.

## 3D planning request

POST /api/v1/plans accepts JSON from the existing local origins without credentials. GET routes retain their existing preflight policy. A route wrapper sanitizes validation and unexpected failures and disables caching. The endpoint projects PlanRequest onto Coordinates before calling aggregate once. The existing concurrent providers retain their deadlines and retry policies. Only their geographical timezones determine the planning zone.

After retrieval, the route captures UTC time and calls plan_activity. This uses score_forecast followed by rank_intervals. The explanation service joins selected intervals to measurements by UTC instant and serializes the result without another network call. No planning state is saved. See the [contract](PLANNING_API.md).

## 4B location and current estimates

The browser checks permission on mount and requests a low-accuracy fix only for a previous grant or an explicit action. A ten-second position timeout, manual city selection and retries cover failures. No IP lookup or location watch. The picker debounces public city names for 350 ms. Manual selection and automatic detection use the same in-memory flow. Abort signals invalidate superseded position callbacks and HTTP responses. The frontend and API round coordinates to two decimals. This reduces precision but does not anonymize a location. Only the rounded pair goes in the POST body and upstream provider queries. Do not log bodies or upstream URLs.

POST /api/v1/current fetches [weather](https://open-meteo.com/en/docs) and [air quality](https://open-meteo.com/en/docs/air-quality-api) current fields concurrently. Each call uses the shared provider transport with an eight-second deadline. Validate current_units, Unix validity time, IANA timezone and individual values using the existing model constraints. The local freshness policy rejects future or older-than-65-minute source times, allowing an hour plus five minutes for updates. An open page warns about ageing estimates without requesting further positions. Refresh fetches new estimates for the same point. Provider timestamps remain independent. No hourly data is substituted. Visibility is returned in metres and displayed in kilometres at or above 1000 m. Official AQI categories reuse the backend classification. No RiskShield scores or plan requests are involved.

## 4C forecast planning and location names

The frontend shares rounded coordinates between current conditions and the activity planner. Automatic detection loads a static city index from the same origin. No coordinates are sent to a reverse-geocoding service. A short-distance approximation selects a city within 10 km and rejects candidates spanning different countries. Missing names never gate a provider request. Manual labels prefer the search result's full country. Labels have no role in forecast timezone selection or scoring.

The form uses the published planning request identifiers. usePlan guards duplicates and invalidates requests on reset, selection and location changes. The client validates consumed response fields and distinguishes provider unavailability from valid exclusions. Outlook renders the server's order, points and evidence. Intl.DateTimeFormat converts UTC instants to the response timezone. A current refresh is independent of forecast planning. There is no location or preference persistence.

## 4D search and presentation

The picker waits 350 ms and aborts outdated searches. The backend normalizes spacing, Unicode punctuation and comma-separated components. Country names can appear after a space. Explicit ISO codes require a comma. An ISO code takes precedence over an identically abbreviated region, so specify the full region and country when needed. The service asks Open-Meteo for up to ten matches with a country filter where available. Geography records use PPL or ADM feature families with historical and abandoned records excluded. Features without codes are accepted for compatibility. Exact folded names are prioritized. The existing Bangalore alias remains compatible with earlier tests. A separate city index supplements verified non-Latin names and folded canonical names when the provider has no exact spelling.

When no match is found, an explicit city qualifier or recognized multiword-query suffix can supply a reference city. A district fallback requires the same country, a normalized spelling match and a point within 35 km. This radius limits candidates and does not prove district membership. A short prefix retry for a doubled vowel still requires a full spelling and proximity check. If no verified district survives, an explicit city_alternative flag indicates an approximate city-centre choice. There are at most three distinct provider queries per search, with the existing transport retry and eight-second deadline. No bulk download is used at runtime.

Automatic matching uses the same rounded coordinates. Within 10 km, reject mixed-country candidates. Keep the nearest city within 2 km. Otherwise prefer a capital or city with at least 250,000 people within 4 additional km of the nearest centre. The word Near denotes proximity. The display never changes the coordinates sent to current conditions or planning.

Forecast view uses the server reference and geographic timezone. The peak US AQI category, lowest apparent temperature, maximum precipitation probability and wind, and minimum visibility are independent summaries of the underlying hours. The peak AQI and the experimental score remain distinct. The bars represent returned hourly contribution totals on a 0-100 scale. Presentation never alters eligibility or reorders windows.

The [earlier hosting proposal](AWS_DEPLOYMENT.md) was archived without deployment.

## Checkpoint 5C · working local demonstration

See the [SAM diagram and recording guide](SAM_DEMO.md). The demo Vite process on 5174 proxies /simulation to 127.0.0.1:3000. SAM emulates the HTTP API proxy, creates a v2 event and invokes demo_entry.handler inside Docker. Mangum dispatches to a separate FastAPI application. Its synthetic inputs pass through the packaged environmental models, combine, plan_activity and explain. The fixed clock is injected into alignment and ranking. The demo never registers live-provider routes, requests device position or falls back to external search. The existing live entry points and rules remain separate. A missing synthetic response marker fails the demo request.

## 5C.1 · live application by default

[Live SAM guide and diagram](SAM_LIVE.md). Port 5173 proxies /live to SAM on 3001, invoking the packaged lambda_entry.handler. Only the SAM Local runtime uses the local FastAPI origins without a deployment origin. Provider calls, original routes and RiskShield remain unchanged. The synthetic frontend on 5174 and its SAM function on 3000 are isolated by path, response marker, allowed origins and scenario validation.
