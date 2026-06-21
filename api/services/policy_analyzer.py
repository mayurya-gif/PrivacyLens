import asyncio
import json
import logging

import anthropic

from api.config import settings

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = """You are a privacy law analyst. Read the following app privacy policy \
and extract structured signals. Return ONLY valid JSON, no preamble, no markdown fences.

{{
  "sells_data": boolean,
  "named_third_parties": [string],
  "retention_period": string,
  "has_opt_out": boolean,
  "transfers_internationally": boolean,
  "has_transfer_safeguards": boolean,
  "collects_children_data": boolean,
  "declared_tracking_domains": [string],
  "red_flags": [string],
  "data_categories_mentioned": [string]
}}

Red flag examples (use exact phrasing or close paraphrase):
"no data deletion mechanism", "sells to data brokers", "shares with law enforcement
without warrant", "policy can change without notice", "children's data collected",
"biometric data shared", "data retained indefinitely"

Privacy policy text:
{policy_text}"""

MAX_POLICY_CHARS = 8000


def _default_signals() -> dict:
    return {
        "sells_data": False,
        "named_third_parties": [],
        "retention_period": "unknown",
        "has_opt_out": False,
        "transfers_internationally": False,
        "has_transfer_safeguards": False,
        "collects_children_data": False,
        "declared_tracking_domains": [],
        "red_flags": [],
        "data_categories_mentioned": [],
    }


def _extract_with_claude(policy_text: str) -> dict:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        messages=[
            {
                "role": "user",
                "content": EXTRACTION_PROMPT.format(policy_text=policy_text),
            }
        ],
    )
    raw = message.content[0].text
    clean = raw.replace("```json", "").replace("```", "").strip()
    parsed = json.loads(clean)
    base = _default_signals()
    base.update({k: v for k, v in parsed.items() if k in base})
    return base


async def extract_policy_signals(policy_text: str) -> dict:
    """Use Claude to extract structured privacy signals from policy text."""
    if not policy_text or len(policy_text.strip()) < 50:
        return _default_signals()

    if not settings.anthropic_api_key or settings.anthropic_api_key.startswith("sk-ant-your"):
        return _heuristic_extract(policy_text)

    truncated = policy_text[:MAX_POLICY_CHARS]

    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_extract_with_claude, truncated),
            timeout=45,
        )
    except (anthropic.APIError, json.JSONDecodeError, IndexError, asyncio.TimeoutError) as exc:
        logger.warning("Claude policy extraction failed, using heuristics: %s", exc)
        return _heuristic_extract(policy_text)


def _heuristic_extract(policy_text: str) -> dict:
    """Fallback extraction when Claude API is unavailable."""
    lower = policy_text.lower()
    signals = _default_signals()

    sell_keywords = ["sell your data", "sell personal information", "data broker", "monetize your data"]
    signals["sells_data"] = any(kw in lower for kw in sell_keywords)

    opt_out_keywords = ["opt out", "opt-out", "unsubscribe", "do not sell", "delete my data"]
    signals["has_opt_out"] = any(kw in lower for kw in opt_out_keywords)

    intl_keywords = ["international transfer", "outside your country", "cross-border", "eu-us"]
    signals["transfers_internationally"] = any(kw in lower for kw in intl_keywords)

    safeguard_keywords = [
        "standard contractual clauses",
        "privacy shield",
        "adequacy decision",
        "binding corporate rules",
    ]
    signals["has_transfer_safeguards"] = any(kw in lower for kw in safeguard_keywords)

    signals["collects_children_data"] = ("children" in lower or "under 13" in lower) and (
        "collect" in lower or "personal information" in lower
    )

    if "indefinitely" in lower or "permanently" in lower:
        signals["retention_period"] = "indefinitely"
    elif "12 month" in lower or "one year" in lower:
        signals["retention_period"] = "12 months"

    ad_partners = []
    for partner in ["Google", "Meta", "Facebook", "Amazon", "AppsFlyer", "Adjust", "Firebase"]:
        if partner.lower() in lower:
            ad_partners.append(partner)
    signals["named_third_parties"] = ad_partners

    red_flags = []
    if not signals["has_opt_out"] and signals["sells_data"]:
        red_flags.append("sells data with no clear opt-out")
    if "without notice" in lower:
        red_flags.append("policy can change without notice")
    if signals["collects_children_data"]:
        red_flags.append("children's data mentioned")
    signals["red_flags"] = red_flags[:5]

    return signals
