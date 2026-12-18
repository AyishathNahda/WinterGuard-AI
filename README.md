# WinterGuard AI

Proactive Winter Health & Safety Intelligence

Checkpoint 1A introduces a static React development screen. The planned product will compare outdoor activity windows using winter forecasts and environmental preferences. No forecast, medical guidance, scoring, backend or cloud integration is available yet.

## Local verification

Tested toolchain on Windows with Node 22.17.0 and npm 10.9.2. From the repository root in PowerShell run

```powershell
Set-Location frontend
npm.cmd ci --ignore-scripts
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --port 5181 --strictPort
```

Open http://127.0.0.1:5181/ and check for the WinterGuard AI heading, development label and teal left border. Stop Vite with Ctrl+C. No environment variables or credentials are needed. Keep package-lock.json with package.json.

See the [plan](docs/PROJECT_PLAN.md), [progress](docs/PROGRESS.md), [AI disclosure](docs/AI_TOOL_DISCLOSURE.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

