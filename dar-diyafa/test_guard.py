from dotenv import load_dotenv; load_dotenv()
from agents import Agent, Runner, InputGuardrailTripwireTriggered
from guardrails import UserCtx, price_guardrail, profile_guardrail
a = Agent(name="Test", instructions="Réponds brièvement.", model="gpt-4o-mini",
          input_guardrails=[price_guardrail, profile_guardrail])
for msg, prof in [("Je publie ma chambre à 4000 DH la nuit", "hote"),
                  ("Je cherche une Dar 100% Femmes à Casa", "homme"),
                  ("Je cherche une Dar 100% Femmes à Casa", "femme")]:
    try:
        Runner.run_sync(a, msg, context=UserCtx("Test", prof)); print("OK  ->", msg, prof)
    except InputGuardrailTripwireTriggered:
        print("BLOQUÉ ->", msg, prof)
