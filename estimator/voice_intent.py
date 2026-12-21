import json
import logging
import os
import re
import urllib.request
from django.conf import settings

logger = logging.getLogger(__name__)

INTENTS = (
    "navigate",
    "summary",
    "budget",
    "how_many",
    "most_expensive",
    "total",
    "year_one",
    "year_two",
    "multiple",
    "visa",
    "unknown",
)

TABS = ("cost_estimate", "analytics", "immigration", "sources")

SYSTEM_PROMPT = """Classify the user's voice query into one intent and optional tab.
Reply ONLY with JSON: {"intent": "...", "tab": "..." or null}.
- navigate: open or switch to a view (tab in cost_estimate, analytics, immigration, sources). E.g. "analytics view", "open citations"
- summary: high-level recap of the team or estimate. E.g. "summarise the team", "snapshot"
- budget: budget headroom, variance, or limit check. E.g. "within our cap", "exceeding allowance"
- how_many: count of people or seats on the assignment. E.g. "headcount check", "staff count"
- most_expensive: single priciest member. E.g. "top earner", "costliest person"
- total: combined cost across both years or overall spend. E.g. "what's our spend over both years", "combined figure"
- year_one: first-year outlay. E.g. "first-year figure", "initial 12 months"
- year_two: second-year outlay. E.g. "following year's spend", "year two figure"
- multiple: salary ratio relative to home pay. E.g. "ratio to base salary", "multiplier on home pay"
- visa: work permit or sponsorship path. E.g. "entry clearance", "sponsorship options"
- unknown: off-topic, greeting, or ambiguous request. E.g. "good morning", "check the forecast"
"""

KEYWORD_RULES = [
    ("budget", ("budget", "within budget", "over budget")),
    ("how_many", ("how many", "headcount", "team size", "people")),
    ("most_expensive", ("most expensive", "priciest", "highest cost")),
    ("summary", ("summary", "summarise", "summarize", "overview")),
    ("visa", ("visa", "route")),
    ("year_one", ("year one", "year 1")),
    ("year_two", ("year two", "year 2")),
    ("multiple", ("multiple",)),
    ("total", ("total", "cost", "two year", "2-year", "2 year")),
]

NAV_VERBS = ("show", "open", "go to")
NAV_TABS = (
    ("analytics", ("analytics", "chart", "charts", "breakdown")),
    ("immigration", ("immigration", "visa")),
    ("sources", ("sources", "source", "citations")),
    ("cost_estimate", ("cost estimate", "estimate", "calculator", "group", "individual")),
)

def _parse_intent_json(content: str) -> dict | None:
    text = (content or "").strip()
    if not text:
        return None
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None

def classify_with_keywords(text: str) -> tuple[str, str | None]:
    lowered = (text or "").lower().strip()
    if any(verb in lowered for verb in NAV_VERBS):
        for tab, kws in NAV_TABS:
            if any(kw in lowered for kw in kws):
                return "navigate", tab
    for intent, kws in KEYWORD_RULES:
        if any(kw in lowered for kw in kws):
            return intent, None
    return "unknown", None


def classify_with_llm(text: str) -> tuple[str, str | None] | None:
    api_key = (getattr(settings, "GROQ_API_KEY", "") or "").strip()
    model = (getattr(settings, "GROQ_MODEL", "") or "").strip()
    if not api_key or not model:
        return None

    payload = {
        "model": model,
        "temperature": 0,
        "reasoning_effort": "low",
        "max_completion_tokens": 300,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
    }

    try:
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": "Mozilla/5.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        parsed = _parse_intent_json(content)
        if not parsed:
            return None
        intent = parsed.get("intent")
        tab = parsed.get("tab")
        if intent not in INTENTS:
            return None
        if tab is not None and tab not in TABS:
            tab = None
        return intent, tab
    except Exception as e:
        logger.warning("Groq intent classification failed (%s): %s", type(e).__name__, e)
        return None


def classify(text: str) -> tuple[str, str | None, str]:
    llm_result = classify_with_llm(text)
    if llm_result is not None:
        intent, tab = llm_result
        return intent, tab, "llm"
    intent, tab = classify_with_keywords(text)
    return intent, tab, "keywords"