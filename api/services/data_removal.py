"""OneRep (or compatible) data broker removal API wrapper."""

import logging
import os

import httpx

logger = logging.getLogger(__name__)

ONEREP_BASE = "https://api.onerep.com/v1"


def _api_key() -> str | None:
    return os.environ.get("DATA_REMOVAL_API_KEY")


async def create_removal_profile(
    first_name: str,
    last_name: str,
    city: str,
    state: str,
    birth_year: int,
) -> dict:
    api_key = _api_key()
    if not api_key:
        logger.warning("DATA_REMOVAL_API_KEY not configured")
        return {"id": None, "status": "unconfigured"}

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            f"{ONEREP_BASE}/profiles",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "first_name": first_name,
                "last_name": last_name,
                "city": city,
                "state": state,
                "birth_year": birth_year,
            },
        )
        resp.raise_for_status()
        return resp.json()


async def get_removal_status(profile_id: str) -> dict:
    api_key = _api_key()
    if not api_key or not profile_id:
        return {"total_found": 0, "total_removed": 0}

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            f"{ONEREP_BASE}/profiles/{profile_id}/scans",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        resp.raise_for_status()
        return resp.json()
