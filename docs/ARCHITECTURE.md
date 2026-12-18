# Local architecture · 1C

React at http://127.0.0.1:5173 calls FastAPI at http://127.0.0.1:8000/health directly from the browser. There is no proxy or persistent connection.

1. Vite supplies the public VITE_API_BASE_URL at development startup or build time. The API client defaults to the local backend.
2. App starts a check on mount or button activation. A pending check disables the button. Effect cleanup aborts the request and prevents stale state updates.
3. The client sends GET without cookies or cache reuse. A five-second timeout covers response headers and JSON reading.
4. FastAPI permits browser reads from http://localhost:5173 and http://127.0.0.1:5173 for GET without credentials. No wildcard origins are allowed. CORS controls browser access and does not authenticate requests.
5. The client accepts a successful HTTP response with nonempty name and version strings and status equal to ok. React announces the last result in a status region. Network or CORS failures, timeouts, HTTP errors and malformed responses allow manual retry.

React StrictMode may start and cancel an extra development request. The check reports process availability at the last attempt. There is no polling or external service check.
