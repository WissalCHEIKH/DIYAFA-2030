# tests/test_core.py — tests sans API OpenAI (gratuits).  Lancer : python -m pytest -q
import os, sys, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import database as db

@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", str(tmp_path / "test.db"))
    monkeypatch.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    db.init_db()

def dar_id(name):
    df = db.list_dars(); return int(df[df["name"] == name]["id"].iloc[0])

def test_reservation_ok_et_total():
    r = db.book(dar_id("Dar Lalla Khadija"), "Lucía", "femme", 2, ["Repas maison", "Visite souk"])
    assert r["ok"] and r["total"] == 420 * 2 + 2 * 120

def test_reservation_refuse_date_ou_duree_invalide():
    did = dar_id("Dar Lalla Khadija")
    assert not db.book(did, "Lucía", "femme", 0, [], checkin="2026-06-12")["ok"]
    assert not db.book(did, "Lucía", "femme", 2, [], checkin="12-06-2026")["ok"]

def test_profil_refuse():
    assert not db.book(dar_id("Dar Lalla Khadija"), "Marco", "homme", 2, [])["ok"]

def test_pack_non_propose():
    assert not db.book(dar_id("Dar Lalla Khadija"), "Lucía", "femme", 2, ["Piscine"])["ok"]

def test_jamais_deux_fois_la_derniere_chambre():
    zid = dar_id("Dar Zineb")
    conn = db.get_conn(); conn.execute("UPDATE dars SET rooms_free = 1 WHERE id = ?", (zid,)); conn.commit(); conn.close()
    res = []
    ts = [threading.Thread(target=lambda n=n: res.append(db.book(zid, n, "femme", 2, []))) for n in ("Lucía", "Emma")]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert sum(r["ok"] for r in res) == 1

def test_refuser_libere_la_chambre():
    did = dar_id("Dar Lalla Khadija"); before = int(db.list_dars().set_index("id").loc[did, "rooms_free"])
    db.book(did, "Lucía", "femme", 2, [])
    bid = int(db.list_bookings()["id"].iloc[0])
    assert db.decide_booking(bid, False)
    assert int(db.list_dars().set_index("id").loc[did, "rooms_free"]) == before

def test_match_classe_par_gouts():
    top = db.match_dars("femme", ["cuisine", "calme", "espagnol"])[0]
    assert top["name"] == "Dar Lalla Khadija" and top["score"] >= 90

def test_rafiq_previent_quand_une_dar_est_publiee():
    db.save_watch("Lucía", "femme", ["cuisine", "calme", "espagnol"], "Casablanca", 500, "fr")
    assert db.list_notifications("Lucía") == []           # rien de nouveau au départ
    db.add_dar("Dar Yasmina", "Yasmina", "Casablanca", "Maârif", "100% Femmes", 400, 1.2, 1,
               ["Repas maison", "Atelier cuisine"], "calme", "FR, Darija, ES")
    notes = db.list_notifications("Lucía")
    assert len(notes) == 1 and "Dar Yasmina" in notes[0]["message"]

def test_brief_hote():
    db.book(dar_id("Dar Lalla Khadija"), "Lucía", "femme", 2, ["Repas maison"])
    assert any("Lucía" in line for line in db.host_brief("Dar Lalla Khadija"))
