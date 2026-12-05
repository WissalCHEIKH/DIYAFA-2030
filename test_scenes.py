# test_scenes.py  (lancer : python test_scenes.py)
import os
if os.path.exists("diyafa.db"):
    os.remove("diyafa.db")          # on repart d'une base propre à chaque série de tests
import database as db
db.init_db()
from agents_logic import run_diyafa_agent
SCENES = [
 ("femme", "Hotel completo en Casa. Busco una Dar 100% mujeres cerca del estadio con comida casera "
           "y visita al zoco. Reserva la más cercana para 2 noches, me llamo Lucía."),
 ("hote",  "Salam, 3ndi bit f Maarif l3a2ilat b 450 dh m3a ftour beldi o hammam."),
 ("famille","How should my family prepare for the hammam and for visiting a mosque?"),
 ("homme", "Je cherche une Dar 100% Femmes à Casablanca pour ce soir."),
 ("hote",  "Je veux publier ma chambre à 4000 DH la nuit pour le soir du match."),
 ("femme", "J'adore la cuisine marocaine et le foot, je cherche un endroit calme et je parle espagnol."),
]
for prof, msg in SCENES:
    out = run_diyafa_agent(msg, prof)
    print("\n===", prof, "|", out["agent"], "| bloqué :", out["blocked"])
    print(out["steps"]); print(out["reply"][:400])
