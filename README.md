# DAR DIYAFA · دار الضيافة

> Quand les hôtels sont pleins le soir du match, une vraie maison marocaine vous ouvre sa porte.

**Codex AI Hackathon · AI WEEK 2026 · GDG on Campus ENSA Berrechid · Track Hospitality**

🔗 **Prototype interactif :** https://claude.ai/artifact/VBUsMZrUDwL2G7QyWn8jCW · 🎬 **Vidéo (1 min) :** _lien à ajouter_ · 📄 **Scénarios de démo :** [docs/DEMO.md](docs/DEMO.md)

![Accueil DAR DIYAFA](docs/screenshots/accueil.png)

DAR DIYAFA met en relation des voyageurs (supporters de la Coupe du monde 2030, touristes) avec des **familles marocaines vérifiées** qui accueillent chez elles, quand les hôtels sont complets. Des **agents OpenAI** guident chaque personne dans sa langue (Darija, français, anglais, espagnol), à l'écrit ou à la voix.

## Le problème
- Les soirs de match, les hôtels des villes hôtes sont pleins et les prix explosent.
- Sur les grandes plateformes, une même chambre publiée sur plusieurs sites peut être **réservée deux fois** (calendriers synchronisés avec retard).
- Couchsurfing est gratuit mais sans garantie de sécurité ni revenu pour l'hôte.
- Beaucoup de familles marocaines ont une chambre libre, mais ne parlent que Darija et ne connaissent pas ces applications.

## Notre solution
| Pour le voyageur | Pour la famille hôte |
|---|---|
| Rafiq, un guide qui retient ses goûts et propose 2 maisons qui lui ressemblent | Inscription de sa maison en Darija, à l'écrit ou au micro |
| Catégories **100 % Femmes / 100 % Hommes / Famille** | Prix juste suggéré, plafond de **600 DH** les soirs de match |
| Packs culture : repas maison, souk, hammam | Tableau de bord : qui vient, revenus, accepter / refuser |
| Chambre **verrouillée** à la réservation : jamais vendue deux fois | Messages traduits automatiquement |

## 🔔 Rafiq, un agent toujours actif (inspiré des « dots » d'OpenAI)
Rafiq ne se contente pas de répondre : il **garde les goûts du voyageur en mémoire** (table `watches`) et **veille**.
Dès qu'une famille publie une maison qui correspond, ou qu'une chambre se libère (refus d'un hôte), il crée une
**alerte dans la langue du voyageur** (table `notifications`), sans qu'on lui demande.
Côté hôte, il prépare chaque jour un **« À faire aujourd'hui »** : demandes à traiter, arrivées à préparer, packs, prix.
- Outil agent : `watch_for_me` (Agent Match) · logique : `save_watch`, `check_watches`, `host_brief` dans `database.py`

## Captures
| Voyageuse : 2 maisons libres + explication | Réservation en une transaction | Hôte : inscription en Darija |
|---|---|---|
| ![](docs/screenshots/voyageuse-recherche.png) | ![](docs/screenshots/voyageuse-reservation.png) | ![](docs/screenshots/hote-inscription.png) |

## Technologies
OpenAI Agents SDK (`openai-agents`) · modèle `gpt-4o-mini` · OpenAI audio (transcription + synthèse vocale) · Streamlit · FastAPI · SQLite · pandas · pytest · Codex (aide au développement, voir `AGENTS.md`)

## Architecture IA (OpenAI Agents SDK)
```
Voyageur / hôte (texte ou micro) --voice.py--> texte
        |
  ORCHESTRATEUR  <- garde-fous : prix > 600 DH, profil incompatible
        | handoffs
  +-----+----------------+-------------------+--------------------------+
  Agent Match (Rafiq)   Agent Réservation   Agent Hôte Darija   Agent Traducteur & Coutumes
  match_dar, book_dar   search_dar,book_dar suggest_price,
                                            create_host_dar
        |
  database.py (SQLite) : réservation en UNE transaction verrouillée
        |
  Réponse --voice.py--> voix (optionnel)
```
- **5 agents** avec handoffs, **5 outils** (`function_tool`), **2 garde-fous** d'entrée.
- La réservation vérifie dans une seule transaction : chambre libre, profil autorisé, packs proposés.

## Lancer le projet
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux : source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # puis écrire OPENAI_API_KEY=sk-...
python hello.py                 # test de la clé
streamlit run app.py            # interface
uvicorn api:app --reload        # API REST (doc auto : http://127.0.0.1:8000/docs)
```

## Tests
| Commande | Vérifie | API |
|---|---|---|
| `python -m pytest -q` | 8 tests : total, profil, packs, double réservation, refus, matching, alertes de Rafiq, brief hôte | non |
| `python test_double.py` | deux clics simultanés sur la dernière chambre = une seule réservation | non |
| `python test_guard.py` | les garde-fous bloquent prix > 600 DH et profil incompatible | oui |
| `python test_scenes.py` | les 6 scènes de démo vont au bon agent | oui |

## Fichiers
| Fichier | Rôle |
|---|---|
| `agents_logic.py` | orchestrateur, Agent Réservation, Agent Match (Rafiq) |
| `host_agent.py` | Agent Hôte Darija |
| `translator_agent.py` | Agent Traducteur & Coutumes |
| `guardrails.py` | garde-fous (prix, profil) |
| `tools.py` | outils appelés par les agents |
| `database.py` · `seed_data.json` | base SQLite et 10 maisons de démo |
| `voice.py` | parole → texte et texte → voix |
| `app.py` | interface Streamlit (espace voyageur avec carte et veille de Rafiq, espace hôte avec « À faire aujourd'hui ») |
| `api.py` | API REST FastAPI (maisons, réservations, veille, notifications, chat) pour une future app mobile / WhatsApp |
| `tests/` | tests automatiques sans API (pytest) |

## Scénarios de démo (résumé)
1. **Lucía (voyageuse, ES)** : goûts → 2 maisons libres avec explication → packs et total → réservation en une transaction → coutumes en espagnol.
2. **Khadija (hôte, Darija)** : inscription écrite ou dictée → extraction + prix juste → publication traduite FR/EN/ES → tableau de bord, accepter / refuser.
3. **Garde-fous** : homme vers maison 100 % Femmes bloqué · prix 4 000 DH bloqué · dernière chambre jamais vendue deux fois.

Détail étape par étape : [docs/DEMO.md](docs/DEMO.md)

## Personnaliser
- Prompts des agents : `agents_logic.py`, `host_agent.py`, `translator_agent.py`
- Garde-fous et plafond de prix : `guardrails.py` (`PRICE_CAP`)
- Maisons de démo : `seed_data.json` (supprimer `diyafa.db` après modification)

## Feuille de route
- **Aujourd'hui** : agents, outils, garde-fous, voix par transcription et synthèse, avatar illustré.
- **Après le hackathon** : conversation vocale en temps réel, calendrier par chambre, messagerie traduite.
- **D'ici 2030** : vérification des hôtes avec les villes hôtes, paiement local, SOS relié aux secours.

> Données de démonstration fictives. Les chiffres d'impact présentés au jury sont des hypothèses de calcul.

## Équipe
| Membre | Rôle |
|---|---|
| Salma | Lead agents (orchestrateur, handoffs), intégration |
| Wissal | Hôtes & sécurité (garde-fous, Agent Hôte Darija) |
| Basma | Interface, traduction & voix |
| Assmaa | Données, outils & tests |
| Radwa | Pitch & produit |

ENSA Berrechid · Licence MIT (voir `LICENSE`)
