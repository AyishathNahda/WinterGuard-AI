# Local packaging and preflight record · 5B

Cloud hosting was considered and deferred. The final architecture uses [SAM Local](SAM_DEMO.md) with no AWS sign-in. Earlier account checks do not establish deployment permissions or future cost coverage.

Local verification covered package integrity, dependency compatibility, Linux Lambda runtime loading, the health event and frontend compilation. Subsequent integration checks exercised HTTP API events through SAM and Docker. See the [development log](PROGRESS.md).

Future hosting would require separate review of provider eligibility, permissions, quotas, cost controls, origins and data handling. Public live-data use remains on hold. Never publish credentials, login URLs, billing details, device locations or generated deployment archives.
