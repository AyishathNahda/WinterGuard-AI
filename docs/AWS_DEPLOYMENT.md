# Archived hosting design · 5A

The final Winter Hacks application uses [AWS SAM Local](SAM_DEMO.md) for both the recording and the separate [live workflow](SAM_LIVE.md). No cloud stack has been deployed.

The earlier Mumbai design considered Amplify Hosting for a static frontend, API Gateway HTTP API for payload v2, Python 3.13 Lambda with Mangum, private S3 artifact storage and CloudFormation. The dormant template in [infra/backend.json](../infra/backend.json), frontend build helper and custom headers document that proposal. They are outside the local startup path. A placeholder build is for compilation checks only.

SAM Local reuses the Linux package produced by [build_lambda.py](../infra/build_lambda.py). The two local templates select different handlers. Docker supplies the runtime. No hosting account, cloud role or upload is needed.

See the [preflight record](AWS_PREFLIGHT.md) for the scope of local verification.
