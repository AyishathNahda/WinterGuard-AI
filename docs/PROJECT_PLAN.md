# WinterGuard AI project plan

Help older adults, caregivers and other users compare outdoor activity windows using current or manually selected coordinates, environmental preferences, activity, duration and preferred time. RiskShield will provide experimental non-clinical comparisons without safety guarantees.

## Roadmap

- 0 completed. Reviewed scope and local environment.
- 1A approved frontend foundation. Verify React rendering, Tailwind styles, strict TypeScript, ESLint and production build.
- 1B manually verified and approved. 1C approved after owner verification of a successful connection.
- 2A approved and published. 2B weather approved and published. 2C air quality approved and published. 2D approved and published.
- 3A approved with refinements. 3B independently verified and published. 3C window ranking independently verified and published. 3D planning API and explanations independently verified and approved.
- 4 pending. Accessible mobile and desktop planner, timeline and comparison with tested live and failure paths.
- 5 optional. Consider Bedrock only after the core journey works.
- 6 pending. Target a December 19 deployment attempt if tests, account eligibility, costs and separate approvals permit. Plan for Amplify Hosting, HTTP API and Lambda through SAM.
- 7 pending. Verify deployed journey, documentation, credits, public repository and a sub-three-minute video showing actual AWS execution.

Stop for review after every checkpoint. Commits, pushes and cloud changes need separate authorization. Stop development at the official December 20 deadline. Registration and eligibility remain with the participant.

## Revised MVP and frontend acceptance criteria

- 4B makes browser Geolocation the primary path on HTTPS or loopback. Explain the purpose and offer **Use my location** for first use. Ask the browser for permission on that action. On returning visits, automatically request one fresh position if permission is already granted. If permission state cannot be queried, keep the explicit action available. Never watch the device continuously.
- Show loading, denial, timeout, unavailable location and low-accuracy states. Offer retry and manual city search in all cases. Allow changing location for remote planning. Display region and country to distinguish matches and require a deliberate selection.
- Use reduced precision before transmission where appropriate. Do not store exact personal coordinates, request addresses or log precise locations. A city name is optional. Display **Current location** without reverse geocoding.
- 4C–4D automatically retrieve and display local outdoor weather and air quality once coordinates are available, before requiring preferences or activity choices. Clearly distinguish outdoor forecasts from indoor conditions. Personalization then leads to an explainable plan.
- Future dashboard acceptance requires separate current outdoor conditions and upcoming forecasts with source, valid time and retrieval time. Do not substitute the first future hour for current conditions. Show unavailable if current data is missing. Identify modeled estimates and distinguish them from observations.
