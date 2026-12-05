# agents_logic.py
from dotenv import load_dotenv
load_dotenv()
from agents import (Agent, Runner, InputGuardrailTripwireTriggered,
                    HandoffOutputItem, ToolCallItem, handoff)
from tools import search_dar, book_dar, match_dar, watch_for_me
from host_agent import host_agent
from translator_agent import translator_agent
from guardrails import UserCtx, price_guardrail, profile_guardrail

MODEL = "gpt-4o-mini"

BOOKING_PROMPT = """Tu es l'Agent Réservation de DAR DIYAFA, plateforme d'hébergement chez des
familles marocaines vérifiées. Réponds TOUJOURS dans la langue du voyageur.
1. Identifie : ville, catégorie (100% Femmes, 100% Hommes ou Famille), budget, packs souhaités
   (Repas maison, Visite souk, Hammam, Mosquée...).
2. Appelle search_dar. Propose au maximum 2 maisons (nom, quartier, distance au stade, prix).
3. Si le voyageur confirme (ou demande de réserver directement), appelle book_dar.
4. N'invente JAMAIS une maison, un prix ou une disponibilité : utilise uniquement les outils.
   Dans book_dar, écris les packs EXACTEMENT comme dans le champ "packs" de la maison (en français).
   Si book_dar répond "Chambre déjà prise", propose tout de suite une autre maison avec search_dar.
   Pour chaque maison proposée, ajoute UNE phrase d'explication (catégorie, distance, langue de l'hôte).
5. Termine par une phrase chaleureuse (thé d'accueil, trajet vers le stade).
6. LANGUE : toute la réponse dans la langue du voyageur, sans mélanger (espagnol = 100 % espagnol).
7. DATES : utilise exactement le champ "dates" renvoyé par book_dar (ex. 2026-06-12 -> 2026-06-14 = du 12 au 14 juin).
8. Réponse courte : 8 lignes maximum."""

MATCH_PROMPT = """Tu es Rafiq, l'Agent Match de DAR DIYAFA (un guide marocain chaleureux en jellaba).
Ton rôle : trouver la maison qui ressemble VRAIMENT au voyageur, comme un ami qui le connaît.
1. Repère ses goûts (cuisine, foot, calme, hammam, souk, médina, artisanat, mer) ET sa langue :
   s'il parle ou écrit espagnol, ajoute "espagnol" ; anglais -> "anglais". Si aucune ville n'est donnée,
   privilégie Casablanca (ville du match). S'il ne donne aucun goût, pose UNE question courte.
2. Appelle match_dar avec ces goûts (en français). Présente les 3 maisons avec leur score en %
   et la raison (« vous aimez la cuisine : repas maison chez Khadija »).
3. Appelle watch_for_me (ville, budget, goûts, langue) : tu restes en veille, comme un agent toujours actif,
   et tu le préviendras si une meilleure Dar se libère ou est publiée. Dis-le-lui en une phrase.
4. N'invente jamais de maison. Réponds dans la langue du voyageur, en 6 lignes maximum."""

TRIAGE_PROMPT = """Tu es l'orchestrateur de DAR DIYAFA. Tu ne réponds pas toi-même aux demandes métier.
- Le voyageur parle de ses goûts, de ce qu'il aime, ou demande « la Dar idéale » -> Agent Match (Rafiq).
- Réserver / chercher une maison précise -> transfère à l'Agent Réservation.
- Une famille ou un hôte qui veut inscrire sa maison (souvent en Darija) -> Agent Hôte Darija.
- Traduction, coutumes, hammam, mosquée, souk, tenue -> Agent Traducteur & Coutumes.
Pour une simple salutation, réponds brièvement dans la langue de l'utilisateur."""
booking_agent = Agent(name="Agent Réservation", model=MODEL,
                      instructions=BOOKING_PROMPT, tools=[search_dar, book_dar])
match_agent = Agent(name="Agent Match (Rafiq)", model=MODEL,
                    instructions=MATCH_PROMPT, tools=[match_dar, book_dar, watch_for_me])

# Noms techniques sans accents pour les handoffs (évite les avertissements du SDK)
HANDOFFS = [handoff(match_agent, tool_name_override="transfer_to_match_rafiq"),
            handoff(booking_agent, tool_name_override="transfer_to_reservation"),
            handoff(host_agent, tool_name_override="transfer_to_hote_darija"),
            handoff(translator_agent, tool_name_override="transfer_to_traducteur_coutumes")]

triage_agent = Agent(name="Orchestrateur", model=MODEL, instructions=TRIAGE_PROMPT,
                     handoffs=HANDOFFS,
                     input_guardrails=[price_guardrail, profile_guardrail])  # sur le 1er agent !
def run_diyafa_agent(user_msg, user_profile, user_name="Invité", history=None, interests=None):
    ctx = UserCtx(name=user_name, profile=user_profile,
                  interests=interests if interests is not None else [])
    inp = (history or []) + [{"role": "user", "content": user_msg}]
    try:
        result = Runner.run_sync(triage_agent, inp, context=ctx)
    except InputGuardrailTripwireTriggered as e:
        try:
            reason = e.guardrail_result.output.output_info.get("reason", "")
        except Exception:
            reason = ""
        return {"reply": "⛔ Demande bloquée par le garde-fou. " + reason,
                "agent": "Garde-fou", "history": history or [], "blocked": True, "steps": []}
    steps = []
    for item in result.new_items:
        if isinstance(item, HandoffOutputItem):
            steps.append("Handoff -> " + item.target_agent.name)
        elif isinstance(item, ToolCallItem):
            steps.append("Outil : " + getattr(item.raw_item, "name", "outil"))
    print(steps)   # visible dans le terminal pour déboguer
    return {"reply": result.final_output, "agent": result.last_agent.name,
            "history": result.to_input_list(), "blocked": False, "steps": steps}

if __name__ == "__main__":   # test en console, sans interface
    print(run_diyafa_agent("Hotel completo en Casa. Busco una Dar 100% mujeres cerca del estadio "
                           "con comida casera y visita al zoco. Reserva la más cercana, 2 noches. "
                           "Me llamo Lucía.", "femme"))
