"""Fixed Jamshedpur pilot rate card (INR) for Electricians & Plumbers."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.constants import ServiceCategory


STANDARD_INSPECTION_MIN_INR = 149
STANDARD_INSPECTION_MAX_INR = 199


@dataclass(frozen=True)
class RateCardItem:
    code: str
    category: str
    task_name: str
    min_inr: int
    max_inr: int
    unit: str
    keywords: tuple[str, ...]
    notes: str = ""


JAMSHEDPUR_RATE_CARD: tuple[RateCardItem, ...] = (
    # Electrician tasks (Jamshedpur local labour rates in INR)
    RateCardItem(
        code="ELEC_INSPECT",
        category=ServiceCategory.ELECTRICIAN.value,
        task_name="Electrical Inspection / Fault Diagnosis",
        min_inr=149,
        max_inr=199,
        unit="visit",
        keywords=("inspection", "check", "fault", "tripping", "no power", "shock", "spark"),
        notes="Adjusted toward final bill if repair is completed during the same visit.",
    ),
    RateCardItem(
        code="ELEC_SWITCH_SOCKET",
        category=ServiceCategory.ELECTRICIAN.value,
        task_name="Switch / Socket Replacement or Repair",
        min_inr=149,
        max_inr=299,
        unit="per point",
        keywords=("switch", "socket", "plug", "board", "regulator", "dimmer"),
        notes="Labour only; switch/socket spare charged at MRP if provided by technician.",
    ),
    RateCardItem(
        code="ELEC_FAN",
        category=ServiceCategory.ELECTRICIAN.value,
        task_name="Ceiling / Exhaust Fan Installation or Capacitor Repair",
        min_inr=199,
        max_inr=399,
        unit="per fan",
        keywords=("fan", "ceiling fan", "exhaust", "capacitor", "condenser", "slow fan", "noise"),
    ),
    RateCardItem(
        code="ELEC_MCB_DB",
        category=ServiceCategory.ELECTRICIAN.value,
        task_name="MCB / Fuse / Distribution Box Repair",
        min_inr=249,
        max_inr=499,
        unit="per unit",
        keywords=("mcb", "fuse", "breaker", "trip", "short circuit", "db box", "main switch"),
    ),
    RateCardItem(
        code="ELEC_LIGHT_FIXTURE",
        category=ServiceCategory.ELECTRICIAN.value,
        task_name="Tubelight / LED / Chandelier Fitting",
        min_inr=149,
        max_inr=349,
        unit="per fixture",
        keywords=("light", "bulb", "tube", "tubelight", "led", "holder", "batten"),
    ),
    RateCardItem(
        code="ELEC_INVERTER_WIRING",
        category=ServiceCategory.ELECTRICIAN.value,
        task_name="Inverter / Stabilizer Setup & Basic Wiring",
        min_inr=399,
        max_inr=799,
        unit="per setup",
        keywords=("inverter", "battery", "ups", "stabilizer", "wiring", "wire", "phase"),
    ),
    # Plumber tasks (Jamshedpur local labour rates in INR)
    RateCardItem(
        code="PLUMB_INSPECT",
        category=ServiceCategory.PLUMBER.value,
        task_name="Plumbing Inspection / Leak Assessment",
        min_inr=149,
        max_inr=199,
        unit="visit",
        keywords=("inspection", "check", "leak", "seepage", "damp", "low pressure"),
        notes="Adjusted toward final bill if repair is completed during the same visit.",
    ),
    RateCardItem(
        code="PLUMB_TAP_MIXER",
        category=ServiceCategory.PLUMBER.value,
        task_name="Tap / Angle Valve / Mixer Replacement or Washers",
        min_inr=149,
        max_inr=349,
        unit="per tap",
        keywords=("tap", "faucet", "mixer", "shower", "valve", "dripping", "bib cock"),
    ),
    RateCardItem(
        code="PLUMB_PIPE_LEAK",
        category=ServiceCategory.PLUMBER.value,
        task_name="Sink / Washbasin / Exposed Pipe Leak Repair",
        min_inr=249,
        max_inr=549,
        unit="per job",
        keywords=("pipe", "sink", "basin", "washbasin", "leaking", "leakage", "pvc", "cpvc", "joint"),
    ),
    RateCardItem(
        code="PLUMB_CLOG_DRAIN",
        category=ServiceCategory.PLUMBER.value,
        task_name="Drain / Sink / Bathroom Trap Unclogging",
        min_inr=249,
        max_inr=599,
        unit="per drain",
        keywords=("clog", "blocked", "blockage", "choked", "drain", "gutter", "overflow"),
    ),
    RateCardItem(
        code="PLUMB_FLUSH_TANK",
        category=ServiceCategory.PLUMBER.value,
        task_name="Toilet Flush Tank / Jet Spray Repair",
        min_inr=199,
        max_inr=449,
        unit="per unit",
        keywords=("flush", "cistern", "commode", "toilet", "jet spray", "health faucet"),
    ),
    RateCardItem(
        code="PLUMB_TANK_MOTOR",
        category=ServiceCategory.PLUMBER.value,
        task_name="Overhead Tank Float Valve / Water Motor Line Repair",
        min_inr=299,
        max_inr=699,
        unit="per job",
        keywords=("tank", "overhead", "motor", "pump", "float", "ball valve", "geyser"),
    ),
)


def format_rate_card_for_prompt() -> str:
    """Format the Jamshedpur INR rate card concisely for LLM system prompting."""
    lines = [
        "Jamshedpur Pilot Rate Card (Labour estimates in INR; parts/materials charged extra at MRP with customer approval):",
        f"- Standard On-Site Inspection Range: INR {STANDARD_INSPECTION_MIN_INR} to {STANDARD_INSPECTION_MAX_INR}",
    ]
    for item in JAMSHEDPUR_RATE_CARD:
        lines.append(
            f"- [{item.code}] ({item.category}) {item.task_name}: INR {item.min_inr}-{item.max_inr} ({item.unit})"
        )
    return "\n".join(lines)


def fallback_analyze_request(
    description: str,
    category_hint: str | None = None,
) -> dict[str, object]:
    """Deterministic rate-card fallback when Groq API is unavailable or unconfigured."""
    text = description.lower()

    elec_matches = [
        item
        for item in JAMSHEDPUR_RATE_CARD
        if item.category == ServiceCategory.ELECTRICIAN.value
        and any(kw in text for kw in item.keywords)
    ]
    plumb_matches = [
        item
        for item in JAMSHEDPUR_RATE_CARD
        if item.category == ServiceCategory.PLUMBER.value
        and any(kw in text for kw in item.keywords)
    ]

    if len(elec_matches) > len(plumb_matches):
        chosen_category = ServiceCategory.ELECTRICIAN.value
        matches = elec_matches
    elif len(plumb_matches) > len(elec_matches):
        chosen_category = ServiceCategory.PLUMBER.value
        matches = plumb_matches
    elif category_hint in (ServiceCategory.ELECTRICIAN.value, ServiceCategory.PLUMBER.value):
        chosen_category = category_hint
        matches = elec_matches if chosen_category == ServiceCategory.ELECTRICIAN.value else plumb_matches
    else:
        # Check broad fallback keywords before declaring unsupported
        if any(w in text for w in ("wire", "current", "power", "electric", "ac ", "geyser")):
            chosen_category = ServiceCategory.ELECTRICIAN.value
            matches = [JAMSHEDPUR_RATE_CARD[0]]
        elif any(w in text for w in ("water", "plumb", "bathroom", "kitchen", "seep")):
            chosen_category = ServiceCategory.PLUMBER.value
            matches = [JAMSHEDPUR_RATE_CARD[6]]
        else:
            return {
                "category": None,
                "is_supported": False,
                "summary": "Could not classify into Electrician or Plumber. LocalX Jamshedpur pilot currently supports Electrician and Plumber jobs only.",
                "estimated_min_inr": STANDARD_INSPECTION_MIN_INR,
                "estimated_max_inr": STANDARD_INSPECTION_MAX_INR,
                "requires_inspection": True,
                "matched_tasks": [],
                "clarifying_note": "Please mention whether you need an Electrician or Plumber and describe the fault.",
                "provider": "fallback_rate_card",
            }

    if not matches:
        matches = [
            next(item for item in JAMSHEDPUR_RATE_CARD if item.category == chosen_category)
        ]

    min_inr = min(item.min_inr for item in matches)
    max_inr = max(item.max_inr for item in matches)
    clean_desc = " ".join(description.strip().split())
    if len(clean_desc) > 140:
        clean_desc = clean_desc[:137] + "..."

    task_names = [item.task_name for item in matches[:3]]
    summary = f"{chosen_category.capitalize()} job: {clean_desc}"

    return {
        "category": chosen_category,
        "is_supported": True,
        "summary": summary,
        "estimated_min_inr": min_inr,
        "estimated_max_inr": max_inr,
        "requires_inspection": True,
        "matched_tasks": task_names,
        "clarifying_note": "Final cost depends on on-site inspection and any spare parts required.",
        "provider": "fallback_rate_card",
    }
