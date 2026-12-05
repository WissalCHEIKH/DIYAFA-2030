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
    # Rafiq toujours actif (comme les "dots" d'OpenAI) : il garde les goûts en mémoire et veille
    c.execute("""CREATE TABLE IF NOT EXISTS watches(id INTEGER PRIMARY KEY AUTOINCREMENT,
        guest TEXT, profile TEXT, interests TEXT, city TEXT, budget INTEGER, lang TEXT,
        active INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,
        guest TEXT, dar_id INTEGER, score INTEGER, message TEXT, seen INTEGER DEFAULT 0,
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
    new_id = cur.lastrowid
    if own:
        conn.commit(); conn.close()
        check_watches(new_id)          # une nouvelle maison : Rafiq prévient les voyageurs concernés
    return new_id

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
    try:
        nights = int(nights)
        if not 1 <= nights <= 30:
            return {"ok": False, "error": "Le séjour doit durer entre 1 et 30 nuits."}
        checkout = (date.fromisoformat(checkin) + timedelta(days=nights)).isoformat()
    except (TypeError, ValueError):
        return {"ok": False, "error": "Date d'arrivée invalide : utilisez le format AAAA-MM-JJ."}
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
    conn.commit(); conn.close()
    if not accept:
        check_watches(b["dar_id"])     # une chambre se libère : Rafiq prévient
    return True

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

# Coordonnées approximatives des quartiers (pour la carte)
DISTRICT_COORDS = {
    "Maârif": (33.5850, -7.6330), "Oasis": (33.5560, -7.6390), "Californie": (33.5390, -7.6200),
    "Bourgogne": (33.5960, -7.6420), "Oudayas": (34.0310, -6.8370), "Agdal": (33.9990, -6.8510),
    "Médina": (31.6300, -7.9890), "Guéliz": (31.6370, -8.0090), "Batha": (34.0610, -4.9830),
    "Ville nouvelle": (34.0330, -5.0000),
}
CITY_COORDS = {"Casablanca": (33.5731, -7.5898), "Rabat": (34.0209, -6.8416),
               "Marrakech": (31.6295, -7.9811), "Fès": (34.0331, -5.0003)}

def list_dars():
    conn = get_conn(); df = pd.read_sql("SELECT * FROM dars", conn); conn.close()
    pos = [DISTRICT_COORDS.get(d, CITY_COORDS.get(c, (33.57, -7.59))) for d, c in zip(df["district"], df["city"])]
    df["lat"] = [p[0] for p in pos]; df["lon"] = [p[1] for p in pos]
    return df

def list_bookings():
    conn = get_conn()
    df = pd.read_sql("""SELECT b.id, b.guest, d.name AS maison, d.city AS ville, b.checkin, b.nights, b.packs, b.total, b.status
        FROM bookings b JOIN dars d ON d.id = b.dar_id ORDER BY b.id DESC""", conn)
    conn.close(); return df

# ---------- Rafiq toujours actif : mémoire + veille + notifications ----------
def save_watch(guest, profile, interests, city="", budget=600, lang="fr"):
    """Enregistre (ou met à jour) ce que le voyageur aime : Rafiq s'en souviendra."""
    conn = get_conn()
    conn.execute("UPDATE watches SET active = 0 WHERE guest = ?", (guest,))
    conn.execute("""INSERT INTO watches(guest,profile,interests,city,budget,lang) VALUES (?,?,?,?,?,?)""",
                 (guest, profile, json.dumps(interests, ensure_ascii=False), city, budget, lang))
    conn.commit(); conn.close()
    return check_watches(silent=True)   # maisons déjà connues : on les mémorise sans notifier

MSG = {
    "fr": "🔔 {guest}, une Dar qui vous ressemble vient de se libérer : {name} ({city}), {price} DH, {score} % pour vous ({why}).",
    "es": "🔔 {guest}, acaba de liberarse una Dar hecha para ti: {name} ({city}), {price} DH, {score} % para ti ({why}).",
    "en": "🔔 {guest}, a Dar that fits you just opened up: {name} ({city}), {price} DH, {score}% match ({why}).",
}

def check_watches(dar_id=None, threshold=74, silent=False):
    """Compare chaque veille active aux maisons libres. Crée une notification par nouvelle bonne maison."""
    conn = get_conn()
    watches = [dict(w) for w in conn.execute("SELECT * FROM watches WHERE active = 1")]
    conn.close()
    created = []
    for w in watches:
        for m in match_dars(w["profile"], json.loads(w["interests"]), w["budget"] or 600):
            if dar_id is not None and m["id"] != dar_id: continue
            if w["city"] and m["city"] != w["city"]: continue
            if m["score"] < threshold: continue
            conn = get_conn()
            seen = conn.execute("SELECT 1 FROM notifications WHERE guest = ? AND dar_id = ?",
                                (w["guest"], m["id"])).fetchone()
            if not seen:
                text = MSG.get(w["lang"], MSG["fr"]).format(guest=w["guest"], name=m["name"], city=m["city"],
                        price=m["price"], score=m["score"], why=", ".join(m["pourquoi"]) or "proche du stade")
                conn.execute("INSERT INTO notifications(guest,dar_id,score,message,seen) VALUES (?,?,?,?,?)",
                             (w["guest"], m["id"], m["score"], "" if silent else text, 2 if silent else 0))
                conn.commit(); created.append(f"{m['name']} ({m['score']} %)" if silent else text)
            conn.close()
    return created

def list_notifications(guest):
    conn = get_conn()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM notifications WHERE guest = ? AND message != '' ORDER BY id DESC LIMIT 10", (guest,))]
    conn.close(); return rows

def host_brief(dar_name):
    """« À faire aujourd'hui » pour la famille hôte : Rafiq prépare sa journée."""
    conn = get_conn()
    d = conn.execute("SELECT * FROM dars WHERE name = ?", (dar_name,)).fetchone()
    if d is None:
        conn.close(); return []
    rows = [dict(r) for r in conn.execute("SELECT * FROM bookings WHERE dar_id = ? ORDER BY checkin", (d["id"],))]
    conn.close()
    todo = []
    pending = [b for b in rows if b["status"] == "pending"]
    if pending:
        todo.append(f"📩 {len(pending)} demande(s) à accepter ou refuser : " + ", ".join(b["guest"] for b in pending))
    for b in rows:
        if b["status"] != "refused":
            packs = json.loads(b["packs"])
            todo.append(f"🫖 Préparer l'arrivée de {b['guest']} le {b['checkin']} ({b['nights']} nuits)"
                        + (f" · packs : {', '.join(packs)}" if packs else ""))
    if d["price"] > 550:
        todo.append("⚖️ Votre prix est proche du plafond (600 DH) : un prix juste attire plus de voyageurs.")
    if d["rooms_free"] > 0:
        todo.append(f"🛏️ {d['rooms_free']} chambre(s) encore libre(s) ce soir de match.")
    return todo or ["✅ Rien d'urgent aujourd'hui. Rafiq vous prévient dès qu'une demande arrive."]

if __name__ == "__main__":
    init_db(); print(list_dars()[["name","city","category","price"]])
