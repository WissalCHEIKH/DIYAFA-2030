# test_double.py — preuve anti-double réservation (sans API)
# Deux voyageuses cliquent en même temps sur la DERNIÈRE chambre : une seule l'obtient.
import threading
import database as db

db.init_db()
conn = db.get_conn()
conn.execute("UPDATE dars SET rooms_free = 1 WHERE name = 'Dar Zineb'"); conn.commit()
dar_id = conn.execute("SELECT id FROM dars WHERE name = 'Dar Zineb'").fetchone()[0]; conn.close()

results = {}
def client(name):
    results[name] = db.book(dar_id, name, "femme", 2, ["Repas maison"])

t1 = threading.Thread(target=client, args=("Lucía",)); t2 = threading.Thread(target=client, args=("Emma",))
t1.start(); t2.start(); t1.join(); t2.join()
for k, v in results.items():
    print(k, "->", "✅ réservée" if v["ok"] else "⛔ " + v["error"])
assert sum(v["ok"] for v in results.values()) == 1, "DOUBLE RÉSERVATION !"
print("OK : une seule réservation pour la dernière chambre.")
