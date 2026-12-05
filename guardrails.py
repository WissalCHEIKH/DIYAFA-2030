"""Deterministic input guardrails for the DAR DIYAFA agents."""

import re
from dataclasses import dataclass, field

from agents import Agent, GuardrailFunctionOutput, RunContextWrapper, input_guardrail

PRICE_CAP = 600  # DH par nuit, plafond indiqué dans le brief d'équipe


@dataclass
class UserCtx:
    name: str
    profile: str  # "femme", "homme", "famille" ou "hote"
    interests: list = field(default_factory=list)   # mémoire des goûts (Agent Match)
    confirmed: bool = False   # le dernier message du voyageur confirme-t-il la réservation ?


_PRICE_RE = re.compile(
    r"(?<!\w)(\d{1,3}(?:[ \u00a0.,]\d{3})+|\d+(?:[.,]\d{1,2})?)"
    r"\s*(?:dhs?|mad|dirhams?)(?!\w)",
    re.IGNORECASE,
)
_WOMEN_ONLY_TERMS = (
    "100% femmes",
    "100 % femmes",
    "femmes uniquement",
    "women only",
    "only women",
    "mujeres",
)


def _last_user_text(inp) -> str:
    """Extract user text from either a string or the SDK's message-list input."""
    if isinstance(inp, str):
        return inp
    if not isinstance(inp, list):
        return ""

    for item in reversed(inp):
        if not isinstance(item, dict) or item.get("role") != "user":
            continue
        content = item.get("content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return " ".join(
                part["text"]
                for part in content
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            )
        return ""
    return ""


def _parse_mad(raw: str) -> float | None:
    amount = raw.replace("\u00a0", " ").strip()
    if re.fullmatch(r"\d{1,3}(?:[ .,]\d{3})+", amount):
        amount = re.sub(r"[ .,]", "", amount)
    else:
        amount = amount.replace(",", ".")
    try:
        return float(amount)
    except ValueError:
        return None


def _prices_above_cap(text: str) -> list[float]:
    prices = []
    for match in _PRICE_RE.finditer(text):
        amount = _parse_mad(match.group(1))
        if amount is not None and amount > PRICE_CAP:
            prices.append(amount)
    return prices


@input_guardrail(name="price_guardrail", run_in_parallel=False)
async def price_guardrail(
    ctx: RunContextWrapper[UserCtx], agent: Agent, inp
) -> GuardrailFunctionOutput:
    """Block a currency-qualified nightly price above the 600 DH cap."""
    del ctx, agent
    too_high = _prices_above_cap(_last_user_text(inp))
    return GuardrailFunctionOutput(
        output_info={
            "reason": (
                f"Prix {too_high[0]:g} DH supérieur au plafond de {PRICE_CAP} DH."
            )
        } if too_high else {},
        tripwire_triggered=bool(too_high),
    )


@input_guardrail(name="profile_guardrail", run_in_parallel=False)
async def profile_guardrail(
    ctx: RunContextWrapper[UserCtx], agent: Agent, inp
) -> GuardrailFunctionOutput:
    """Block a male visitor explicitly requesting a women-only house."""
    del agent
    text = " ".join(_last_user_text(inp).casefold().split())
    profile = getattr(ctx.context, "profile", None)
    blocked = profile == "homme" and any(term in text for term in _WOMEN_ONLY_TERMS)
    return GuardrailFunctionOutput(
        output_info={
            "reason": (
                "Cette maison est réservée aux voyageuses (100 % Femmes). "
                "Je peux proposer une Dar 100 % Hommes ou Famille."
            )
        } if blocked else {},
        tripwire_triggered=blocked,
    )
