"""Groq LLM customer request analyzer grounded in the Jamshedpur INR rate card."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.constants import ServiceCategory
from app.core.rate_card import (
    STANDARD_INSPECTION_MAX_INR,
    STANDARD_INSPECTION_MIN_INR,
    fallback_analyze_request,
    format_rate_card_for_prompt,
)

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = f"""You are LocalX's service intake assistant for Jamshedpur, Jharkhand (pincodes 831001 and 831005).
Your job is to classify a customer's home repair problem, write a concise actionable summary for the technician, and estimate a realistic INR labour price range using ONLY the rate card below.

SUPPORTED CATEGORIES IN THIS PILOT:
- "electrician"
- "plumber"

If the request is clearly NOT an electrical or plumbing job (e.g., house cleaning, carpentry, painting, salon, car repair), set "is_supported": false and "category": null, and explain politely in "clarifying_note" that LocalX currently supports Electricians and Plumbers only in Jamshedpur.

{format_rate_card_for_prompt()}

Return ONLY a valid JSON object with these exact keys:
{{
  "category": "electrician" | "plumber" | null,
  "is_supported": true | false,
  "summary": "Short 1-2 sentence technician-ready job summary",
  "estimated_min_inr": <integer>,
  "estimated_max_inr": <integer>,
  "requires_inspection": true | false,
  "matched_tasks": ["Task Name 1", ...],
  "clarifying_note": "Short note on what inspection/parts might change the final quote"
}}"""


def _coerce_groq_payload(
    raw: dict[str, Any],
    description: str,
    category_hint: str | None,
) -> dict[str, Any]:
    is_supported = bool(raw.get("is_supported", True))
    raw_cat = raw.get("category")
    valid_cats = {ServiceCategory.ELECTRICIAN.value, ServiceCategory.PLUMBER.value}

    if isinstance(raw_cat, str):
        raw_cat = raw_cat.strip().lower()
    if raw_cat not in valid_cats:
        if is_supported and category_hint in valid_cats:
            raw_cat = category_hint
        else:
            is_supported = False
            raw_cat = None

    try:
        min_inr = int(raw.get("estimated_min_inr", STANDARD_INSPECTION_MIN_INR))
    except (TypeError, ValueError):
        min_inr = STANDARD_INSPECTION_MIN_INR

    try:
        max_inr = int(raw.get("estimated_max_inr", STANDARD_INSPECTION_MAX_INR))
    except (TypeError, ValueError):
        max_inr = STANDARD_INSPECTION_MAX_INR

    min_inr = max(99, min_inr)
    max_inr = max(min_inr, max_inr)

    summary = str(raw.get("summary") or "").strip()
    if not summary:
        summary = f"Service request: {description.strip()[:140]}"

    matched_tasks_raw = raw.get("matched_tasks")
    matched_tasks = (
        [str(item).strip() for item in matched_tasks_raw if str(item).strip()][:5]
        if isinstance(matched_tasks_raw, list)
        else []
    )

    clarifying_note = str(raw.get("clarifying_note") or "").strip() or (
        "Estimate covers standard labour; spare parts require customer approval."
    )

    return {
        "category": raw_cat,
        "is_supported": is_supported,
        "summary": summary,
        "estimated_min_inr": min_inr,
        "estimated_max_inr": max_inr,
        "requires_inspection": bool(raw.get("requires_inspection", True)),
        "matched_tasks": matched_tasks,
        "clarifying_note": clarifying_note,
        "provider": "groq",
    }


def analyze_request_with_groq(
    description: str,
    pincode_cluster: str | None = None,
    category_hint: str | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Analyze a customer problem description via Groq API, falling back to the local rate card."""
    settings = get_settings()
    api_key = settings.GROQ_API_KEY.strip()
    if not api_key:
        return fallback_analyze_request(description, category_hint=category_hint)

    user_prompt_parts = [f"Customer description: {description.strip()}"]
    if pincode_cluster:
        user_prompt_parts.append(f"Jamshedpur pincode cluster: {pincode_cluster}")
    if category_hint:
        user_prompt_parts.append(f"Customer selected category hint: {category_hint}")

    payload = {
        "model": settings.GROQ_MODEL,
        "temperature": 0.1,
        "max_tokens": 350,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": "\n".join(user_prompt_parts)},
        ],
    }

    url = f"{settings.GROQ_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        if http_client is not None:
            response = http_client.post(
                url,
                headers=headers,
                json=payload,
                timeout=settings.GROQ_TIMEOUT_SECONDS,
            )
        else:
            with httpx.Client(timeout=settings.GROQ_TIMEOUT_SECONDS) as client:
                response = client.post(url, headers=headers, json=payload)

        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            raise ValueError("Groq response JSON is not an object")
        return _coerce_groq_payload(parsed, description=description, category_hint=category_hint)
    except Exception as exc:
        logger.warning("Groq intake failed (%s); using Jamshedpur rate-card fallback", exc)
        return fallback_analyze_request(description, category_hint=category_hint)
