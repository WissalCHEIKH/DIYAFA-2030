# api.py — API REST de DAR DIYAFA (pour une future app mobile / WhatsApp)
# Lancer : uvicorn api:app --reload --port 8000   ->  documentation auto : http://127.0.0.1:8000/docs
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import database as db

app = FastAPI(title="DAR DIYAFA API", version="1.0",
              description="Maisons, réservations anti-double, veille de Rafiq et agents OpenAI.")
db.init_db()

class BookingIn(BaseModel):
    dar_id: int
    guest: str
    profile: str           # femme | homme | famille
    nights: int = 2
    packs: list[str] = []
    checkin: str = "2026-06-12"

class WatchIn(BaseModel):
    guest: str
    profile: str
    interests: list[str]
    city: str = ""
    budget: int = 600
    lang: str = "fr"

class ChatIn(BaseModel):
    message: str
    profile: str = "famille"
    guest: str = "Invité"

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/dars")
def dars(city: str = "", category: str = ""):
    df = db.list_dars()
    if city: df = df[df["city"] == city]
    if category: df = df[df["category"] == category]
    return df.to_dict(orient="records")

@app.get("/match")
def match(profile: str, interests: str, budget: int = 600):
    """interests séparés par des virgules, ex. cuisine,calme,espagnol"""
    return db.match_dars(profile, [i.strip() for i in interests.split(",") if i.strip()], budget)

@app.post("/bookings")
def book(b: BookingIn):
    r = db.book(b.dar_id, b.guest, b.profile, b.nights, b.packs, checkin=b.checkin)
    if not r["ok"]:
        raise HTTPException(status_code=409, detail=r["error"])   # 409 = conflit (ex. chambre déjà prise)
    return r

@app.post("/bookings/{booking_id}/decision")
def decide(booking_id: int, accept: bool):
    if not db.decide_booking(booking_id, accept):
        raise HTTPException(status_code=404, detail="Réservation introuvable ou déjà traitée")
    return {"ok": True}

@app.post("/watches")
def watch(w: WatchIn):
    return {"ok": True, "deja_connues": db.save_watch(w.guest, w.profile, w.interests, w.city, w.budget, w.lang)}

@app.get("/notifications/{guest}")
def notifications(guest: str):
    return db.list_notifications(guest)

@app.get("/hosts/{dar_name}/brief")
def brief(dar_name: str):
    return db.host_brief(dar_name)

@app.post("/chat")
def chat(c: ChatIn):
    from agents_logic import run_diyafa_agent      # import ici : l'API marche sans clé pour le reste
    out = run_diyafa_agent(c.message, c.profile, user_name=c.guest)
    return {"agent": out["agent"], "reply": out["reply"], "blocked": out["blocked"], "steps": out["steps"]}
