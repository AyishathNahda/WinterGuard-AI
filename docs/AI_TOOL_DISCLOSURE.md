# AI tool disclosure

ChatGPT supported planning and technical review. Codex assisted with implementation, tests, troubleshooting, documentation and the submission draft. The owner independently reviewed the application and approved 5C.1 and the final SAM Local architecture. RiskShield runs deterministic rules without an AI service.

## Historical notes beginning December 18, 2026

- ChatGPT provided project planning, technical review and guidance.
- Codex inspected the environment, implemented the frontend foundation, configured Git exclusions, prepared documentation and ran verification commands.

The project owner reviewed and approved the architecture, stack, scope, structure and roadmap before implementation. The owner independently verified the development server, compilation, linting, production build and clean installation, then approved checkpoint 1A. Automated results are recorded in [Progress](PROGRESS.md).

The current frontend has no runtime AI integration. Include tools actually used in the submission write-up.
Codex configured Python 3.13 alongside the existing interpreter with owner approval, implemented the FastAPI health endpoint, settings and tests, and verified local HTTP responses. The owner manually verified the backend environment and functionality and approved 1B.
Codex implemented checkpoint 1C and ran frontend checks, backend tests and Edge connectivity checks. The owner manually confirmed the successful frontend connection and approved 1C.
Codex reviewed provider documentation, implemented the 2A manual geocoding backend, ran mocked and live tests and documented the owner-requested automatic-location roadmap. The owner confirmed PowerShell searches for Bangalore, New Delhi, London and Qatar and approved 2A.
Codex reviewed Open-Meteo documentation, implemented the weather API and shared HTTP handling, and ran synthetic and public city tests. The owner checked Doha against Google Weather, noted plausible differences across providers and times, and approved 2B.
Codex verified the air quality provider contract, implemented the 2C API, ran synthetic tests and live public city checks, and compared separate timestamp sets. The owner approved 2C and reported an older backend process and port conflict.
Codex implemented 2D concurrent retrieval and exact timestamp matching, tested synthetic cases and compared live public city data with the two separate endpoints. Human verification of 2D is pending.
December 19, 2026. The owner approved the 3A mathematical design with policy refinements. Codex implemented 3B scoring, wrote synthetic tests and ran the backend suite. The owner independently verified and approved 3B.
December 19, 2026. Codex implemented 3C interval ranking and synthetic tests, ran regressions and checked example outputs. The owner independently verified and approved 3C.

December 19, 2026. Codex integrated the planning endpoint, wrote deterministic explanations and synthetic tests, generated examples and checked four live public city forecasts. The endpoint uses no generative AI. The owner independently verified all 286 tests and the live API and approved 3D.

December 19, 2026. Codex implemented the 4A React preview, original SVG illustrations and icons, and responsive CSS. It ran local browser layout and interaction checks. The owner approved the design with removal of the public service check. Codex applied that correction.

December 19, 2026. Codex checked Open-Meteo documentation, implemented the 4B browser location and current estimate flow, wrote backend tests and verified live public city data with isolated Chrome scenarios. The owner independently verified and approved 4B.

December 19, 2026. Codex connected the 4C planner, checked GeoNames terms, transformed the licensed locality index and tested live and simulated planning outcomes. Owner review is pending.

December 19, 2026. The owner tested 4C and requested usability corrections. Codex inspected geographic sources, adapted GeoNames data, refined search and forecast explanations, tested live and synthetic cases and documented remaining coverage gaps. Review of 4C and 4D is pending.

The owner reviewed and approved the combined 4C and 4D MVP with a final UI correction. Codex removed public technical breakdowns, retained source credits and cautions, and preserved the backend evidence and safeguards.

December 19, 2026. Codex reviewed official public AWS pricing and Open-Meteo terms, prepared Lambda packaging, production guards, infrastructure and the runbook, and ran local tests. The owner selected Mumbai and confirmed that account eligibility is unknown. Human review of 5A is pending. No AWS account access or deployment.

December 19, 2026. Codex ran the Linux runtime and local test suites, verified AWS CLI capabilities, reviewed the provider and competition terms, and prepared the 5B preflight and concurrency proposal. The owner requested a hold on public deployment. No sign-in or cloud changes.

December 20, 2026. Codex implemented the isolated local SAM demonstration, authored synthetic input fixtures, prepared PowerShell commands, and ran backend, Docker, frontend and browser checks. The owner chose SAM and approved installation. Independent review of the 5C changes is pending. ChatGPT assisted with planning and technical guidance. No AI model participates in the application’s scoring or explanations.

December 20, 2026. Codex connected the existing live app to SAM Local, separated the browser origins, and tested manual and permission-based location handling with public city centres in an isolated Edge profile. The owner requested restoration of the 4D experience. The owner subsequently approved 5C.1.
