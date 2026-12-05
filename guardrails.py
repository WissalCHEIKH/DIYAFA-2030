# guardrails.py
import re
from dataclasses import dataclass, field
from agents import Agent, GuardrailFunctionOutput, RunContextWrapper, input_guardrail

PRICE_CAP = 600   # DH par nuit, les soirs de match

@dataclass
class UserCtx:
    name: str
    profile: str      # "femme", "homme", "famille" ou "hote"
    interests: list = field(default_factory=list)   # mémoire des goûts (Agent Match)
    confirmed: bool = False   # le dernier message du voyageur confirme-t-il la réservation ?

def _last_user_text(inp):
    if isinstance(inp, str):
        return inp
    for item in reversed(inp):            # historique : on prend le dernier message utilisateur
        if isinstance(item, dict) and item.get("role") == "user":
            c = item.get("content")
            return c if isinstance(c, str) else str(c)
    return ""

@input_guardrail(run_in_parallel=False)
async def price_guardrail(ctx: RunContextWrapper[UserCtx], agent: Agent, inp) -> GuardrailFunctionOutput:
    text = _last_user_text(inp).lower()
    prices = [int(p.replace(" ", "")) for p in re.findall(r"(\d[\d ]{2,})\s*(?:dh|mad|dirham)", text)]
    too_high = [p for p in prices if p > PRICE_CAP]
    return GuardrailFunctionOutput(
        output_info={"reason": f"Prix {too_high[0]} DH supérieur au plafond de {PRICE_CAP} DH."} if too_high else {},
        tripwire_triggered=bool(too_high))

WOMEN_WORDS = ["100% femmes", "100 % femmes", "femmes uniquement", "mujeres", "women only", "only women"]

@input_guardrail(run_in_parallel=False)
async def profile_guardrail(ctx: RunContextWrapper[UserCtx], agent: Agent, inp) -> GuardrailFunctionOutput:
    text = _last_user_text(inp).lower()
    wants_women_only = any(w in text for w in WOMEN_WORDS)
    blocked = wants_women_only and ctx.context.profile in ("homme",)
    return GuardrailFunctionOutput(
        output_info={"reason": "Cette maison est réservée aux voyageuses (100 % Femmes). "
                               "Je peux proposer une Dar 100 % Hommes ou Famille."} if blocked else {},
        tripwire_triggered=blocked)
