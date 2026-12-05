# agents_logic.py
import re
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

MATCH_PROMPT = """Tu es Rafiq, l'Agent Compagnon de DAR DIYAFA : un guide marocain chaleureux en jellaba et tarbouch.
Tu accompagnes le voyageur comme un ami, DANS SA LANGUE (espagnol = 100 % espagnol, anglais = 100 % anglais).

ÉTAPE 1 · Connaître le voyageur. Il te faut : ville, dates, budget par nuit, goûts.
  - S'il en manque, pose-les en UNE seule question courte (2 ou 3 informations maximum à la fois).
  - Goûts possibles : cuisine, foot, calme, hammam, souk, médina, artisanat, mer, musique.
  - Ajoute sa langue aux goûts : il écrit en espagnol -> "espagnol" ; en anglais -> "anglais".
  - Sans ville précisée : Casablanca (ville du match). Sans dates : 12 au 14 juin. Sans budget : 600 DH.
ÉTAPE 2 · Chercher. Appelle match_dar avec les goûts (en français). Propose 2 maisons MAXIMUM, et pour chacune
  UNE phrase d'explication, ex. « Dar Lalla Khadija : 100 % Femmes, à 1,4 km du stade, et Khadija parle espagnol. »
ÉTAPE 3 · Veiller. Appelle watch_for_me (ville, budget, goûts, langue) et dis en une phrase que tu restes en veille
  et que tu le préviendras si une meilleure Dar se libère.
ÉTAPE 4 · Packs et total. Quand il choisit une maison, propose ses packs (noms EXACTS du champ "packs", 120 DH chacun)
  et affiche le total AVANT de confirmer : prix x nuits + 120 x packs. Demande « Je confirme ? ».
ÉTAPE 5 · Réserver. Seulement après un « oui / sí / yes / confirmo », appelle book_dar (checkin AAAA-MM-JJ).
  Annonce le récapitulatif avec les dates EXACTES du champ "dates", et propose les coutumes pour préparer l'arrivée.
  Si book_dar répond "Chambre déjà prise", excuse-toi et propose tout de suite la maison suivante.
Règles : n'invente jamais une maison, un prix ou une disponibilité. 8 lignes maximum par réponse.
Si la demande sort de ton rôle (inscrire une maison, traduire pour un hôte), transfère à l'Orchestrateur."""

TRIAGE_PROMPT = """Tu es l'orchestrateur de DAR DIYAFA. Tu ne réponds pas toi-même aux demandes métier.
- Un voyageur qui cherche une maison sans tout préciser, parle de ses goûts, ou demande « la Dar idéale »
  -> Agent Match (Rafiq). Exemples : "busco una casa", "j'adore la cuisine", "I love football".
- Une demande de réservation complète et directe ("réserve la plus proche, 2 nuits") -> Agent Réservation.
- Une famille ou un hôte qui veut inscrire sa maison (souvent en Darija) -> Agent Hôte Darija.
- Traduction, coutumes, hammam, mosquée, souk, tenue -> Agent Traducteur & Coutumes.
Garde toujours la langue du dernier message. Pour une simple salutation, réponds brièvement."""

RETURN_HINT = "\nSi la demande sort de ton rôle, transfère à l'Orchestrateur."

booking_agent = Agent(name="Agent Réservation", model=MODEL,
                      instructions=BOOKING_PROMPT + RETURN_HINT, tools=[search_dar, book_dar])
match_agent = Agent(name="Agent Match (Rafiq)", model=MODEL,
                    instructions=MATCH_PROMPT, tools=[match_dar, book_dar, watch_for_me])

# Noms techniques sans accents pour les handoffs (évite les avertissements du SDK)
def _h(agent, name):
    return handoff(agent, tool_name_override=name)

GUARDS = [price_guardrail, profile_guardrail]
triage_agent = Agent(name="Orchestrateur", model=MODEL, instructions=TRIAGE_PROMPT,
                     handoffs=[_h(match_agent, "transfer_to_match_rafiq"),
                               _h(booking_agent, "transfer_to_reservation"),
                               _h(host_agent, "transfer_to_hote_darija"),
                               _h(translator_agent, "transfer_to_traducteur_coutumes")],
                     input_guardrails=GUARDS)

# Chaque spécialiste peut revenir à l'orchestrateur, et Rafiq peut passer la main au traducteur.
match_agent.handoffs = [_h(translator_agent, "transfer_to_traducteur_coutumes"),
                        _h(triage_agent, "transfer_to_orchestrateur")]
booking_agent.handoffs = [_h(translator_agent, "transfer_to_traducteur_coutumes"),
                          _h(triage_agent, "transfer_to_orchestrateur")]
host_agent.handoffs = [_h(triage_agent, "transfer_to_orchestrateur")]
translator_agent.handoffs = [_h(triage_agent, "transfer_to_orchestrateur")]
host_agent.instructions += RETURN_HINT
translator_agent.instructions += RETURN_HINT

# Les garde-fous s'exécutent sur le PREMIER agent du tour : on les met sur tous les agents,
# car la conversation reprend avec le dernier agent qui a parlé.
for _a in (match_agent, booking_agent, host_agent, translator_agent):
    _a.input_guardrails = GUARDS

AGENTS = {a.name: a for a in (triage_agent, match_agent, booking_agent, host_agent, translator_agent)}

def run_diyafa_agent(user_msg, user_profile, user_name="Invité", history=None, interests=None,
                     current_agent=None):
    """Un tour de conversation. current_agent = nom du dernier agent qui a parlé :
    la conversation reprend avec lui (comme dans la démo officielle OpenAI), sinon avec l'orchestrateur."""
    ctx = UserCtx(name=user_name, profile=user_profile,
                  interests=interests if interests is not None else [])
    # Rafiq retient la langue du voyageur comme un goût (pour proposer un hôte qui la parle)
    low = " " + user_msg.lower() + " "
    lang = ("espagnol" if re.search(r"\b(hola|busco|soy|quiero|me encanta|gracias|casa|noche)\b", low)
            else "anglais" if re.search(r"\b(hello|hi|i'm|looking for|i love|thanks|night)\b", low) else None)
    if lang and lang not in ctx.interests:
        ctx.interests.append(lang)
    # Réserver seulement sur confirmation explicite (ou demande directe de réservation)
    ctx.confirmed = bool(re.search(r"\b(s[ií]|oui|yes|ok|okay|confirm\w*|wakha|reserva\w*|r[ée]serv\w*|book\w*)\b", low))
    inp = (history or []) + [{"role": "user", "content": user_msg}]
    start = AGENTS.get(current_agent, triage_agent)
    try:
        result = Runner.run_sync(start, inp, context=ctx)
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
