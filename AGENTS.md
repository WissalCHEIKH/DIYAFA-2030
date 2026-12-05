# AGENTS.md — instructions pour Codex (et tout agent de code)

## Projet
DAR DIYAFA : plateforme d'hébergement chez des familles marocaines vérifiées quand les hôtels sont pleins (Coupe du monde 2030).
Python 3.10+, OpenAI Agents SDK (`openai-agents`), Streamlit, SQLite.

## Commandes
- Installer : `pip install -r requirements.txt`
- Lancer l'interface : `streamlit run app.py`
- Tests sans API (à lancer après chaque changement de `database.py`) : `python -m pytest -q` (8 tests) et `python test_double.py`
- API REST : `uvicorn api:app --reload` (doc : /docs)
- Tests avec API : `python test_guard.py`, puis `python test_scenes.py`
- Base cassée : supprimer `diyafa.db` (elle se recrée depuis `seed_data.json`)

## Architecture
- `agents_logic.py` : orchestrateur (triage) + Agent Réservation + Agent Match (Rafiq). Point d'entrée : `run_diyafa_agent()`.
- `host_agent.py`, `translator_agent.py` : agents spécialisés, branchés en handoff sur l'orchestrateur.
- `guardrails.py` : garde-fous d'entrée, attachés au PREMIER agent (orchestrateur) uniquement.
- `tools.py` : `@function_tool` appelés par les agents ; ils passent toujours par `database.py`.
- `database.py` : seule couche qui touche SQLite. Contient aussi la veille de Rafiq (`save_watch`, `check_watches`, `host_brief`).
- `api.py` : API FastAPI qui réutilise `database.py` et `run_diyafa_agent()`.

## Règles à respecter
- Ne jamais inventer une maison, un prix ou une disponibilité : toujours passer par un outil.
- Plafond de prix : `PRICE_CAP = 600` DH (dans `guardrails.py` et `tools.py`) ; ne pas le contourner.
- `book()` doit rester UNE transaction (`BEGIN IMMEDIATE`) qui vérifie chambre libre + profil + packs.
- Une maison « 100% Femmes » n'est jamais réservable par le profil `homme`.
- Les noms d'agents sont affichés au jury : ne pas les renommer sans mettre à jour `app.py`.
- Les réponses aux utilisateurs sont dans leur langue (Darija, français, anglais, espagnol).
- Ne jamais committer `.env` ni `diyafa.db`.

## Style
- Code et commentaires courts, en français.
- Une modification = un test lancé = un commit avec un message clair.
