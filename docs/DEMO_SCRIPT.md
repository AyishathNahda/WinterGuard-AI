# WinterGuard AI · 2 minute 45 second recording

## Before recording

Follow the [one-time setup and launch commands](SAM_DEMO.md). Rehearse once, then capture a clean start with Docker running. Record at 1080p, enlarge the terminal text, mute notifications and crop personal paths, unrelated containers and browser tabs. Use only **127.0.0.1:5174** and the synthetic SAM server on **3000**. Keep the simulation label visible whenever possible.

Start with **Cold morning, clearing skies** and no preferences. Capture the launch before the walk-through, then use a short shot of the opening screen as the introduction. Cut startup waits only. Leave time to read the results. The numbers below are expected outputs for these exact selections.

| Time | Screen direction | Voiceover |
| --- | --- | --- |
| 0:00–0:16 | Hold on the winter illustration and synthetic banner. Point at the current conditions. | “You have an hour for a walk today. It feels like minus sixteen outside. Waiting for a warmer afternoon sounds sensible, but what if the air is cleaner later? WinterGuard helps you weigh that choice.” |
| 0:16–0:39 | Show the demo launcher, SAM starting and the Docker Lambda container. Cut to the health response and the React launch. | “This demonstration runs locally. The open-source AWS SAM CLI emulates an HTTP API and starts a Python Lambda runtime in Docker. React sends requests through that API to FastAPI. We use simulated Toronto measurements and a fixed clock so anyone can repeat the comparison.” |
| 0:39–1:02 | Return to 5174. Show US AQI 121. Select Walking, 1 hour, Anytime. Leave preferences clear. Click Generate my plan. | “Here it’s six in the morning. The US Air Quality Index is one hundred and twenty-one. I’ll choose a one-hour walk, any time, with no extra preferences. RiskShield compares the available hours for cold, air quality, wind and weather, and checks for hazards that can rule out a walk.” |
| 1:02–1:20 | Hold on 1–2 PM, then show the explanation and alternatives. | “The first choice is one to two this afternoon. It feels like five degrees Celsius and the air quality index is sixty. I can see why this hour ranks first, plus alternatives if my schedule changes.” |
| 1:20–1:48 | Select Air quality and regenerate. Hold on 3–4 PM. Show the earlier option in the alternatives. | “Now I’ll change just one thing. Cleaner air matters more to me. The walk moves to three. It feels like minus three, but the air quality index drops to twenty-six. The forecast stayed exactly the same. RiskShield recalculated the concern for every hour using my new preference, and the cleaner, colder hour came out ahead.” |
| 1:48–2:04 | Show the matching SAM handler invocation and POST /api/v1/plans 200. Return to the plan. | “Here’s the request reaching the Lambda handler through SAM. Only the inputs are fixtures. The engine calculates the scores, compares the average and peak concern, and returns the ranked windows with reasons.” |
| 2:04–2:30 | Switch to Heavy snow and low visibility. Confirm Walking, 1 hour, Anytime. Generate again. Pause on the exclusion reasons. | “What if conditions stay poor all day? Here, heavy snow cuts visibility to two hundred and fifty metres. There’s no favourable time. A lower average score can’t override the visibility safeguard. Instead of sending me out in the least bad hour, WinterGuard explains why I might want to change my plans.” |
| 2:30–2:45 | Hold on the result. Fade to the project name and repository URL with “Synthetic inputs · AWS SAM Local”. | “That’s the goal of WinterGuard AI. Compare the whole outing, understand the trade-offs and know when to wait. These are experimental planning scores, never a guarantee of safety.” |

## Export check

Keep the final cut at 2:45 including titles. Verify readable text, clear narration and the synthetic disclosure. Check that the shared video plays when signed out. Use the [submission text](SUBMISSION.md) with the repository and video links.
