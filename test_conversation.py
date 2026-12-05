# test_conversation.py — conversation complète de Lucía avec Rafiq (5 tours, comme devant le jury)
# Lancer : python test_conversation.py
import os
if os.path.exists("diyafa.db"):
    os.remove("diyafa.db")
import database as db
db.init_db()
from agents_logic import run_diyafa_agent

TOURS = [
    "Hola, soy Lucía. Busco una casa para el partido de Marruecos-España.",
    "En Casablanca, del 12 al 14 de junio, unos 450 dírhams por noche.",
    "Me encanta la cocina y el fútbol, y busco un sitio tranquilo.",
    "La primera, con comida casera y visita al zoco. ¿Cuánto es en total?",
    "Sí, confirmo.",
]
history, agent, interests = [], None, []
for i, msg in enumerate(TOURS, 1):
    out = run_diyafa_agent(msg, "femme", user_name="Lucía", history=history,
                           interests=interests, current_agent=agent)
    history = out["history"]
    agent = None if out["blocked"] else out["agent"]
    print(f"\n--- Tour {i} | Lucía : {msg}")
    print(f"    {out['agent']} | étapes : {out['steps']}")
    print("    " + out["reply"].replace("\n", "\n    ")[:700])
print("\nRéservations :", db.list_bookings()[["guest", "maison", "checkin", "total"]].to_dict("records"))
print("Mémoire de Rafiq :", interests)
