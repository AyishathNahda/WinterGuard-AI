# WinterGuard AI — A better time for a winter walk

The warmest hour of a winter day can have worse air quality. Walkers, caregivers and commuters have to weigh cold, pollution, wind and visibility across the whole time they expect to spend outside.

WinterGuard AI turns that comparison into a personalised plan. Its original RiskShield engine evaluates contiguous forecast intervals, gives extra weight to selected concerns and checks individual hazards before ranking the remaining windows. It explains the trade-offs and can decline to recommend a time.

In a synthetic Toronto scenario, a one-hour walk moves from 1 PM to 3 PM when the walker prioritises cleaner air. US AQI falls from 60 to 26 at the cost of a colder walk. In heavy snow with 250 metres of visibility, no window qualifies.

**AWS integration.** The open-source AWS SAM CLI emulates an HTTP API and invokes a Python Lambda handler in Docker. React sends real requests to FastAPI through SAM Local. Only the environmental inputs and clock are simulated. RiskShield computes all rankings and explanations on demand.

This local submission uses no deployed cloud resources. Live provider integrations remain separate from the recording. RiskShield is an experimental decision aid with deterministic rules and no medical or safety guarantees.

[Source and setup](https://github.com/AyishathNahda/WinterGuard-AI) · [AI development disclosure](AI_TOOL_DISCLOSURE.md)
