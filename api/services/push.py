import logging
import os
import time
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)


def _apns_configured() -> bool:
    required = ("APNS_KEY_ID", "APNS_TEAM_ID", "APNS_AUTH_KEY_PATH", "APNS_BUNDLE_ID")
    return all(os.environ.get(key) for key in required)


async def send_push_notifications(
    tokens: list[str],
    title: str,
    body: str,
    bundle_id: str,
    data: dict | None = None,
) -> None:
    """Send APNs push notifications when configured; otherwise log only."""
    if not tokens:
        return

    if not _apns_configured():
        logger.info(
            "APNs not configured — would notify %d device(s) for %s: %s",
            len(tokens),
            bundle_id,
            body,
        )
        return

    try:
        import jwt
    except ImportError:
        logger.warning("PyJWT not installed — skipping push notifications")
        return

    key_id = os.environ["APNS_KEY_ID"]
    team_id = os.environ["APNS_TEAM_ID"]
    auth_key = Path(os.environ["APNS_AUTH_KEY_PATH"]).read_text()
    app_bundle = os.environ["APNS_BUNDLE_ID"]

    token = jwt.encode(
        {"iss": team_id, "iat": int(time.time())},
        auth_key,
        algorithm="ES256",
        headers={"kid": key_id},
    )

    async with httpx.AsyncClient(http2=True) as client:
        for device_token in tokens:
            payload = {
                "aps": {
                    "alert": {"title": title, "body": body},
                    "sound": "default",
                    "badge": 1,
                },
                "bundleId": bundle_id,
                **(data or {}),
            }
            try:
                await client.post(
                    f"https://api.push.apple.com/3/device/{device_token}",
                    headers={
                        "authorization": f"bearer {token}",
                        "apns-topic": app_bundle,
                        "apns-push-type": "alert",
                    },
                    json=payload,
                    timeout=10,
                )
            except Exception:
                logger.exception("Failed to send push to %s", device_token[:8])
