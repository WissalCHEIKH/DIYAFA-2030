import json
from datetime import date, timedelta
from agents import RunContextWrapper, function_tool
import database as db

PRICE_CAP = 600
PACK_PRICE = 120

@function_tool
def search_dar(city: str, category: str, max_price: int = 600) -> str:
    """Cherche des maisons Dar Diyafa disponibles.
    Args:
        city: ville (Casablanca, Rabat, Marrakech, Fès).
        category: exactement "100% Femmes", "100% Hommes" ou "Famille".
        max_price: budget maximum par nuit en DH.
    """
    return json.dumps(db.search_dars(city, category, min(max_price, PRICE_CAP)), ensure_ascii=False)

@function_tool
def book_dar(ctx: RunContextWrapper, dar_id: int, guest_name: str, nights: int, packs: list[str],
             checkin: str = "2026-06-12") -> str:
    """Réserve une maison pour le voyageur avec ses packs culturels.
    Args:
        dar_id: identifiant de la maison (champ id renvoyé par search_dar).
        guest_name: prénom du voyageur.
        nights: nombre de nuits.
        packs: liste des packs choisis, EXACTEMENT comme dans la maison, ex. ["Repas maison", "Visite souk"].
        checkin: date d'arrivée AAAA-MM-JJ.
    """
    profile = getattr(ctx.context, "profile", "famille")
    if not getattr(ctx.context, "confirmed", True):
        return json.dumps({"ok": False, "error": "PAS ENCORE CONFIRMÉ : affiche le total et demande au voyageur "
                           "« Je confirme ? ». Appelle book_dar seulement après son oui."}, ensure_ascii=False)
    # Le Mondial a lieu en 2026 (démo) : on corrige une année erronée donnée par le modèle.
    if len(checkin) == 10 and checkin[:4] != "2026":
        checkin = "2026" + checkin[4:]
    try:
        nights = int(nights)
        checkout = (date.fromisoformat(checkin) + timedelta(days=nights)).isoformat()
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "error": "Date d'arrivée ou durée invalide."}, ensure_ascii=False)
    # Pas de doublon : même voyageur, même maison, mêmes dates = réservation déjà faite.
    conn = db.get_conn()
    dup = conn.execute("""SELECT id, total FROM bookings
                          WHERE guest = ? AND dar_id = ? AND checkin = ? AND checkout = ?
                            AND status != 'refused'""",
                       (guest_name, dar_id, checkin, checkout)).fetchone()
    conn.close()
    if dup:
        return json.dumps({"ok": True, "deja_reservee": True, "total": dup["total"],
                           "message": "Cette réservation existe déjà, ne pas la refaire."}, ensure_ascii=False)
    return json.dumps(db.book(dar_id, guest_name, profile, nights, packs, PACK_PRICE, checkin), ensure_ascii=False)

@function_tool
def suggest_price(city: str, km: float, match_day: bool) -> str:
    """Propose un prix juste par nuit et rappelle le plafond des soirs de match."""
    base = {"Casablanca": 450, "Rabat": 420, "Marrakech": 480, "Fès": 380}.get(city, 400)
    price = base - int(km * 10) + (60 if match_day else 0)
    return json.dumps({"prix_conseille": min(price, PRICE_CAP), "plafond": PRICE_CAP})

@function_tool
def create_host_dar(name: str, host: str, city: str, district: str, category: str, price: int,
                    packs: list[str], rules: str, languages: str) -> str:
    """Publie la maison d'une famille hôte dans le catalogue. category: "100% Femmes", "100% Hommes" ou "Famille"."""
    if price > PRICE_CAP:
        return json.dumps({"ok": False, "error": f"Prix supérieur au plafond de {PRICE_CAP} DH"})
    new_id = db.add_dar(name, host, city, district, category, price, 2.0, 1, packs, rules, languages)
    return json.dumps({"ok": True, "id": new_id})


@function_tool
def match_dar(ctx: RunContextWrapper, interests: list[str]) -> str:
    """Trouve les 3 maisons qui correspondent le mieux aux goûts du voyageur.
    Args:
        interests: centres d'intérêt en français, ex. ["cuisine", "foot", "calme", "espagnol",
                   "hammam", "souk", "médina", "artisanat", "mer"].
    """
    profile = getattr(ctx.context, "profile", "famille")
    mem = getattr(ctx.context, "interests", None)
    if mem is not None:                      # Rafiq garde la mémoire des goûts
        for i in interests:
            if i not in mem: mem.append(i)
        interests = mem
    return json.dumps(db.match_dars(profile, interests), ensure_ascii=False)


@function_tool
def watch_for_me(ctx: RunContextWrapper, city: str, budget: int, interests: list[str], lang: str = "fr") -> str:
    """Rafiq reste en veille pour ce voyageur (comme un agent toujours actif) : il garde ses goûts
    en mémoire et le prévient si une meilleure maison se libère ou est publiée.
    Args:
        city: ville souhaitée ("" si peu importe).
        budget: budget max par nuit en DH.
        interests: goûts en français, ex. ["cuisine", "foot", "calme"].
        lang: langue du voyageur ("fr", "es", "en").
    """
    profile = getattr(ctx.context, "profile", "famille")
    guest = getattr(ctx.context, "name", "Invité")
    created = db.save_watch(guest, profile, interests, city, min(budget, PRICE_CAP), lang)
    return json.dumps({"ok": True, "veille": "active", "notifications_creees": created}, ensure_ascii=False)
