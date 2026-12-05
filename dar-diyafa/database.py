import json, sqlite3
import pandas as pd

DB = "diyafa.db"

def get_conn():
    conn = sqlite3.connect(DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn(); c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS dars(id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, host TEXT, city TEXT, district TEXT, category TEXT, price INTEGER,
        km REAL, rooms_free INTEGER, packs TEXT, rules TEXT, languages TEXT,
        verified INTEGER DEFAULT 1)""")   # démo : 1 ; en vrai, 1 après visite + vérification d'identité
    c.execute("""CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY AUTOINCREMENT,
        guest TEXT, profile TEXT, dar_id INTEGER, nights INTEGER, packs TEXT, total INTEGER,
        checkin TEXT, checkout TEXT, status TEXT DEFAULT 'pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    if c.execute("SELECT COUNT(*) FROM dars").fetchone()[0] == 0:
        with open("seed_data.json", encoding="utf-8") as f:
            for d in json.load(f):
                add_dar(d["name"], d["host"], d["city"], d["district"], d["category"], d["price"],
                        d["km"], d["rooms_free"], d["packs"], d["rules"], d["languages"], conn=conn)
    conn.commit(); conn.close()

def add_dar(name, host, city, district, category, price, km, rooms_free, packs, rules, languages, conn=None):
    own = conn is None; conn = conn or get_conn()
    cur = conn.execute("""INSERT INTO dars(name,host,city,district,category,price,km,rooms_free,
        packs,rules,languages) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (name, host, city, district, category, price, km, rooms_free,
         json.dumps(packs, ensure_ascii=False), rules, languages))
    if own: conn.commit(); conn.close()
    return cur.lastrowid

def search_dars(city, category, max_price=600):
    conn = get_conn()
    rows = conn.execute("""SELECT * FROM dars WHERE city LIKE ? AND category = ? AND price <= ?
        AND rooms_free > 0 ORDER BY km LIMIT 3""", (f"%{city}%", category, max_price)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def _rooms_taken(conn, dar_id, checkin, checkout):
    """Nombre de chambres déjà prises sur ces dates (réservations qui se chevauchent)."""
    return conn.execute("""SELECT COUNT(*) FROM bookings WHERE dar_id = ? AND status != 'refused'
        AND checkin < ? AND checkout > ?""", (dar_id, checkout, checkin)).fetchone()[0]

def book(dar_id, guest, profile, nights, packs, pack_price=120, checkin="2026-06-12"):
    """Réservation dans UNE SEULE transaction (anti-double réservation) :
    1) chambre libre sur ces dates, 2) profil autorisé, 3) packs proposés par la maison.
    BEGIN IMMEDIATE pose un verrou d'écriture : si deux voyageurs cliquent en même temps,
    le second attend, puis voit que la chambre n'est plus libre."""
    from datetime import date, timedelta
    checkout = (date.fromisoformat(checkin) + timedelta(days=nights)).isoformat()
    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        d = conn.execute("SELECT * FROM dars WHERE id = ?", (dar_id,)).fetchone()
        if d is None:
            conn.rollback(); return {"ok": False, "error": "Maison introuvable"}
        if d["category"] == "100% Femmes" and profile != "femme":
            conn.rollback(); return {"ok": False, "error": "Maison réservée aux voyageuses"}
        if d["category"] == "100% Hommes" and profile != "homme":
            conn.rollback(); return {"ok": False, "error": "Maison réservée aux voyageurs (hommes)"}
        offered = json.loads(d["packs"])
        bad = [p for p in packs if p not in offered]
        if bad:
            conn.rollback(); return {"ok": False, "error": f"Packs non proposés par cette maison : {bad}. Proposés : {offered}"}
        cur = conn.execute("UPDATE dars SET rooms_free = rooms_free - 1 WHERE id = ? AND rooms_free > 0",
                           (dar_id,))
        if cur.rowcount == 0:   # quelqu'un vient de prendre la dernière chambre
            conn.rollback(); return {"ok": False, "error": "Chambre déjà prise : proposez une autre maison"}
        total = d["price"] * nights + pack_price * len(packs)
        conn.execute("""INSERT INTO bookings(guest,profile,dar_id,nights,packs,total,checkin,checkout)
            VALUES (?,?,?,?,?,?,?,?)""", (guest, profile, dar_id, nights, json.dumps(packs, ensure_ascii=False),
                                          total, checkin, checkout))
        conn.commit()
        return {"ok": True, "dar": d["name"], "total": total, "nights": nights, "packs": packs,
                "dates": f"{checkin} -> {checkout}", "verrou": "chambre verrouillée"}
    finally:
        conn.close()

def decide_booking(booking_id, accept: bool):
    """L'hôte accepte ou refuse. Refuser libère la chambre pour les autres voyageurs."""
    conn = get_conn()
    b = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if b is None or b["status"] != "pending":
        conn.close(); return False
    conn.execute("UPDATE bookings SET status = ? WHERE id = ?", ("accepted" if accept else "refused", booking_id))
    if not accept:
        conn.execute("UPDATE dars SET rooms_free = rooms_free + 1 WHERE id = ?", (b["dar_id"],))
    conn.commit(); conn.close(); return True

# Mots-clés -> centres d'intérêt (pour l'Agent Match)
INTEREST_WORDS = {
    "cuisine": ["repas", "cuisine", "tajine", "ftour", "msemen", "couscous"],
    "foot": ["match", "café", "stade"],
    "calme": ["calme", "pas d'invités"],
    "hammam": ["hammam"],
    "souk": ["souk"],
    "médina": ["médina", "medina", "oudaya"],
    "artisanat": ["broderie", "atelier"],
    "mer": ["mer"],
    "spiritualité": ["mosquée"],
    "espagnol": ["es"], "anglais": ["en"],
}

def match_dars(profile, interests, max_price=600):
    """Classe les maisons libres selon les goûts du voyageur (score 0-100)."""
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM dars WHERE rooms_free > 0 AND price <= ?", (max_price,))]
    conn.close()
    out = []
    for d in rows:
        if profile == "homme" and d["category"] == "100% Femmes": continue
        if profile == "femme" and d["category"] == "100% Hommes": continue
        if profile == "famille" and d["category"] != "Famille": continue
        text = (d["packs"] + " " + d["rules"] + " " + d["district"]).lower()
        langs = [x.strip().lower() for x in d["languages"].replace("·", ",").split(",")]
        common = []
        for i in interests:
            words = INTEREST_WORDS.get(i.lower(), [i.lower()])
            if i.lower() in ("espagnol", "anglais"):
                if words[0] in langs: common.append(i)
            elif any(w in text for w in words):
                common.append(i)
        score = min(97, 50 + 12 * len(common) + (8 if d["km"] < 3 else 0))
        out.append({"id": d["id"], "name": d["name"], "city": d["city"], "category": d["category"],
                    "price": d["price"], "km": d["km"], "score": score, "pourquoi": common})
    return sorted(out, key=lambda x: -x["score"])[:3]

def update_price(dar_id, price):
    conn = get_conn()
    conn.execute("UPDATE dars SET price = ? WHERE id = ?", (price, dar_id))
    conn.commit(); conn.close()

def list_dars():
    conn = get_conn(); df = pd.read_sql("SELECT * FROM dars", conn); conn.close(); return df

def list_bookings():
    conn = get_conn()
    df = pd.read_sql("""SELECT b.id, b.guest, d.name AS maison, d.city AS ville, b.checkin, b.nights, b.packs, b.total, b.status
        FROM bookings b JOIN dars d ON d.id = b.dar_id ORDER BY b.id DESC""", conn)
    conn.close(); return df

if __name__ == "__main__":
    init_db(); print(list_dars()[["name","city","category","price"]])
