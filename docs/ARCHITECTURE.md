# Local architecture · 1C

React at http://127.0.0.1:5173 calls FastAPI at http://127.0.0.1:8000/health directly from the browser. There is no proxy or persistent connection.

1. Vite supplies the public VITE_API_BASE_URL at development startup or build time. The API client defaults to the local backend.
2. App starts a check on mount or button activation. A pending check disables the button. Effect cleanup aborts the request and prevents stale state updates.
3. The client sends GET without cookies or cache reuse. A five-second timeout covers response headers and JSON reading.
4. FastAPI permits browser reads from http://localhost:5173 and http://127.0.0.1:5173 for GET without credentials. No wildcard origins are allowed. CORS controls browser access and does not authenticate requests.
5. The client accepts a successful HTTP response with nonempty name and version strings and status equal to ok. React announces the last result in a status region. Network or CORS failures, timeouts, HTTP errors and malformed responses allow manual retry.

React StrictMode may start and cancel an extra development request. The check reports process availability at the last attempt. There is no polling or external service check.

## 2A manual location lookup

GET /api/v1/locations validates the city query. The service accepts a Geocoder protocol. The FastAPI dependency supplies an OpenMeteo adapter with a request-scoped asynchronous HTTPX client. The provider uses encoded parameters, a three-second per-operation timeout and one retry after 200 ms on network failures, timeouts or upstream 5xx. The service call has an eight-second overall deadline including alias requests. Rate limits are returned without retry.

Open-Meteo admin1 becomes region. Empty provider results, including timing-only objects, return an empty list. Invalid rows fail the batch. IDs are deduplicated and at most ten choices are returned. For the exact unqualified query Bangalore, also search Bengaluru. This is a spelling expansion, not an automatic selection. Both requests must succeed.

## Planned direct location path

Coordinates validates finite numeric latitude and longitude independently of Location, which adds manual search metadata. Future weather, air quality and plan requests will accept coordinates without a name or ID. Resolve timezone from forecast metadata when unavailable. No reverse geocoding dependency.

In 4B the browser will obtain a single position with permission over HTTPS, reduce precision before transmission and discard the raw fix. Use request bodies for personal coordinates and exclude bodies, query strings and precise locations from application and infrastructure logs. Avoid storing fixes. Use Current location as the label. Manual search remains available for other places or when detection fails. Both paths will feed automatic outdoor forecast retrieval. No browser positioning or forecast requests are implemented yet.
