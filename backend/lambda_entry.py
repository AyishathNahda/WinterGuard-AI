"""HTTP API v2 entry point for live SAM Local and future hosted use."""
import logging
import os

from mangum import Mangum

# Lambda captures stderr. Suppress per-request traces, including adapter exceptions.
logging.disable(logging.CRITICAL)
LOCAL = os.environ.get("AWS_SAM_LOCAL") == "true"
if not LOCAL and not os.environ.get("WG_FRONTEND_ORIGIN"):
    raise RuntimeError("Set WG_FRONTEND_ORIGIN before invoking Lambda")

from app.main import app

_adapter = Mangum(app, lifespan="off")


def handler(event: dict, context: object) -> dict:
    try:
        # Never route a replay request to a live provider, even with a miswired proxy.
        if LOCAL and "scenario" in (event.get("queryStringParameters") or {}):
            return {"statusCode": 400, "body": "Synthetic scenarios require the demo server."}
        response = _adapter(event, context)
        if LOCAL:
            response.setdefault("headers", {})["x-winterguard-mode"] = "live"
        response.setdefault("headers", {})["cache-control"] = "no-store"
        return response
    except Exception:
        return {"statusCode": 500, "headers": {"cache-control": "no-store"},
                "body": "Request could not be processed."}
