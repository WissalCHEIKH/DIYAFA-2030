"""DAR DIYAFA — interface voyageur et hôte (Streamlit).

Structure :
- barre latérale : marque, choix de l'espace, navigation ;
- zone principale : pages voyageur (maisons, réservations, pourquoi) et hôte (tableau de bord, demandes, maison, messages) ;
- panneau Rafiq : conversation avec les agents OpenAI, au clavier ou au micro.
"""
import html
import json
import re

from dotenv import load_dotenv
import streamlit as st
import streamlit.components.v1 as components

import database as db
from agents_logic import run_diyafa_agent
from localize import in_darija

load_dotenv()
st.set_page_config(page_title="DAR DIYAFA", page_icon="🏠", layout="wide", initial_sidebar_state="expanded")
db.init_db()

# --------------------------------------------------------------------------------------
# Données de démonstration
# --------------------------------------------------------------------------------------
MY_DAR = "Dar Lalla Khadija"
PROFILES = {"femme": "Voyageuse", "homme": "Voyageur", "famille": "Famille", "hote": "Hôte marocain(e)"}
DEMANDS = [
    {"id": "amira", "i": "AB", "c": "#6D5BD0", "name": "Amira Benali", "country": "France", "when": "Demain", "nights": 3,
     "match": "Match de groupe · Rabat (train)", "packs": ["Hammam"], "total": "1 380 DH",
     "msg": "Bonjour, est-ce que je peux arriver vers 15 h ?", "ar": "السلام، واش نقدر نوصل مع الثلاثة؟"},
    {"id": "sofia", "i": "SR", "c": "#0F6B45", "name": "Sofia Rossi", "country": "Italie", "when": "Samedi", "nights": 2,
     "match": "Huitième de finale", "packs": ["Repas maison", "Hammam"], "total": "1 080 DH",
     "msg": "Ciao! I would love to learn how to cook tajine with you.", "ar": "السلام! بغيت نتعلم نطيب الطاجين معاك."},
]
DAR_IMAGES = {
    "Dar Lalla Khadija": "https://dynamic-media-cdn.tripadvisor.com/media/photo-o/2a/f8/95/74/caption.jpg?h=1800&s=1&w=1800",
    "Dar Zineb": "https://a0.muscache.com/im/pictures/430dfd6c-5dc8-46ed-9050-bf5e32316359.jpg",
    "Dar Bennani": "https://s-light.tiket.photos/t/01E25EBZS3W0FY9GTG6C42E1SE/t_htl-dskt/tix-hotel/images-web/2023/03/05/023e41e0-25a2-49be-bb36-1b1d254df54f-1677982481955-84b06ff19cfadbe83fcbe031b65f00c9.jpg",
    "Dar Si Ahmed": "https://i.pinimg.com/originals/9e/65/36/9e6536c1d98896c07a6f5f5eaa9a1209.jpg",
    "Dar Oudaya": "https://www.hotelsmarrakesh.org/data/Photos/OriginalPhoto/7032/703216/703216012/photo-riad-jardin-secret-marrakesh-1.JPEG",
    "Dar Nour": "https://a0.muscache.com/im/pictures/hosting/Hosting-U3RheVN1cHBseUxpc3Rpbmc6OTg0MDY2NTk1MzAxMDc3OTAy/original/262feb14-25d4-4f9f-9d4d-f8efa3d0db14.jpeg",
    "Riad Yasmine": "https://bynder.onthebeach.co.uk/cdn-cgi/image/width%3D1400%2Cquality%3D80%2Cfit%3Dcover%2Cformat%3Dauto/m/27dae022ddd538e8/original/Riad-Fes-Maya-Morocco-Fes-General-view-1.jpg",
    "Dar Moulay": "https://substackcdn.com/image/fetch/%24s_%21zP7E%21%2Cf_auto%2Cq_auto%3Agood%2Cfl_progressive%3Asteep/https%3A/substack-post-media.s3.amazonaws.com/public/images/ea338508-294d-48bc-a44b-fe9ae754cf23_3024x4032.jpeg",
    "Dar Fassia": "https://images.trvl-media.com/lodging/100000000/99620000/99610400/99610376/679bbde0.jpg?impolicy=resizecrop&ra=fill&rh=575&rw=575",
    "Dar Chraibi": "https://www.darborj.com/assets/images/about/img_8083.jpg",
}
CITIES = [("Casablanca", "Match de groupe", "Ce soir · 21:00", 95), ("Rabat", "Match de groupe", "Demain · 18:00", 72),
          ("Marrakech", "Huitième de finale", "Samedi · 20:00", 66), ("Fès", "Match de groupe", "Dimanche · 17:00", 51)]
DEMOS_VOY = {
    "Trouver ma Dar": "Hotel completo en Casa. Busco una Dar 100% mujeres cerca del estadio para 2 noches.",
    "Coutumes": "How should my family prepare for the hammam and for visiting a mosque?",
}
DEMOS_HOTE = {
    "Inscrire ma maison": "Salam, 3ndi bit f Maarif l3a2ilat b 450 dh m3a ftour beldi o hammam.",
    "Traduire une réponse": "Traduis en espagnol : merhba bik, ghadi nkhalli lik atay o sarout 3and jara.",
}
SHOW_FR_UNDER_DARIJA = True
TRAVELER_NAV = [("Maisons", ":material/holiday_village:"), ("Mes réservations", ":material/event_available:"),
                ("Pourquoi DAR DIYAFA", ":material/info:")]
HOST_NAV = [("Tableau de bord", ":material/space_dashboard:"), ("Demandes", ":material/inbox:"),
            ("Ma maison", ":material/home:"), ("Messages", ":material/forum:"), ("Pourquoi nous", ":material/info:")]

# --------------------------------------------------------------------------------------
# Icônes (tracés type Lucide, 24×24, trait 2)
# --------------------------------------------------------------------------------------
_ICONS = {
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "home": '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    "bed": '<path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "wallet": '<rect x="2" y="6" width="20" height="14" rx="2"/><path d="M16 13h2M2 10h20"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "alert": '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
    "trophy": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6M18 9h1.5a2.5 2.5 0 0 0 0-5H18M4 22h16M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    "tag": '<path d="M12.6 2.6A2 2 0 0 0 11.2 2H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .6 1.4l8.7 8.7a2.4 2.4 0 0 0 3.4 0l6.6-6.6a2.4 2.4 0 0 0 0-3.4z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
    "route": '<circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/>',
    "volume": '<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>',
    "mic": '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v3"/>',
    "msg": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "ban": '<circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/>',
    "cup": '<path d="M17 8h1a4 4 0 1 1 0 8h-1M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Z"/><path d="M6 2v2M10 2v2M14 2v2"/>',
    "scale": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1ZM2 16l3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1ZM7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    "arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "trend": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
}


def icon(name, size=16, color="currentColor", stroke=2):
    return (f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{_ICONS[name]}</svg>')


LOGO = ('<svg width="34" height="34" viewBox="0 0 40 40"><rect width="40" height="40" rx="10" fill="#B3122E"/>'
        '<g transform="translate(20 20)"><rect x="-9" y="-9" width="18" height="18" fill="#10372A"/>'
        '<rect x="-9" y="-9" width="18" height="18" fill="#10372A" transform="rotate(45)"/>'
        '<circle r="3.6" fill="#B3122E"/></g></svg>')
RAFIQ = ('<svg viewBox="0 0 64 64" width="{s}" height="{s}"><circle cx="32" cy="32" r="32" fill="#E8F1EC"/>'
         '<clipPath id="rq"><circle cx="32" cy="32" r="32"/></clipPath><g clip-path="url(#rq)">'
         '<path d="M17 56 L32 33 L47 56 Z" fill="#cdb894"/><path d="M8 70 C10 52 19 45 32 45 C45 45 54 52 56 70 Z" fill="#efe3c8"/>'
         '<ellipse cx="32" cy="32" rx="9.5" ry="10.5" fill="#c98e62"/><path d="M22.6 32 Q23 43 32 44 Q41 43 41.4 32 Q39 38 32 38.5 Q25 38 22.6 32 Z" fill="#3b2a20"/>'
         '<circle cx="28" cy="31" r="1.2" fill="#2a1d15"/><circle cx="36" cy="31" r="1.2" fill="#2a1d15"/>'
         '<path d="M23 24 L25 13 L39 13 L41 24 Z" fill="#b3122e"/><ellipse cx="32" cy="13.5" rx="7.2" ry="1.6" fill="#8e0d24"/></g></svg>')


def esc(x):
    return html.escape(str(x), quote=True)


def badge(text, tone="neutral", ico=None):
    return f'<span class="badge {tone}">{icon(ico, 12) if ico else ""}{esc(text)}</span>'


CATEGORY_TONE = {"100% Femmes": "rose", "100% Hommes": "blue", "Famille": "gold"}

# --------------------------------------------------------------------------------------
# Styles
# --------------------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root{
  --bg:#F7F5F1; --surface:#FFFFFF; --surface-2:#FBFAF7; --border:#E9E3DA; --border-strong:#DCD4C8;
  --text:#1C1917; --muted:#6F6862; --subtle:#A39C95;
  --brand:#0F6B45; --brand-600:#0B5A3A; --brand-50:#EAF4EE; --brand-100:#D5EADD;
  --side:#10372A; --side-2:#174634;
  --red:#B3122E; --red-50:#FCEDEF; --gold:#B3122E; --gold-50:#FCEDEF; --blue:#2C5C9E; --blue-50:#EAF1FA; --rose:#B0335A; --rose-50:#FBECF1;
  --radius:12px; --shadow:0 1px 2px rgba(28,25,23,.05), 0 1px 1px rgba(28,25,23,.03);
}
html, body, .stApp, .stMarkdown, p, div, label, button, input, textarea, select, h1, h2, h3, h4, li, td, th { font-family:'Inter', system-ui, sans-serif; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family:'Material Symbols Rounded'!important; }
.stApp { background-color:var(--bg); background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='84' height='84' viewBox='0 0 84 84'%3E%3Cg fill='none' stroke='%23B3122E' stroke-opacity='.07' stroke-width='1.2'%3E%3Crect x='24' y='24' width='36' height='36'/%3E%3Crect x='24' y='24' width='36' height='36' transform='rotate(45 42 42)'/%3E%3Ccircle cx='42' cy='42' r='7'/%3E%3Cpath d='M0 0l12 12M84 0L72 12M0 84l12-12M84 84L72 72'/%3E%3C/g%3E%3Cg fill='%230F6B45' fill-opacity='.06'%3E%3Cpath d='M42 36l2 4 4 2-4 2-2 4-2-4-4-2 4-2z'/%3E%3C/g%3E%3C/svg%3E"); background-attachment:fixed; color:var(--text); }
.stApp::before { content:''; position:fixed; top:0; left:0; right:0; height:6px; background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='10'%3E%3Crect width='28' height='10' fill='%230F6B45'/%3E%3Cpath d='M7 1L9 5L7 9L5 5Z' fill='%23B3122E'/%3E%3Cpath d='M21 1L23 5L21 9L19 5Z' fill='%23ffffff'/%3E%3C/svg%3E"); background-size:auto 6px; z-index:1000; }
#MainMenu, footer, header[data-testid="stHeader"] { visibility:hidden; height:0; }
.block-container { max-width:1480px; padding:18px 28px 40px; }
h1,h2,h3,h4 { color:var(--text)!important; letter-spacing:-.01em; font-weight:650!important; }
p, li, label, span { color:inherit; }
.ico { flex:none; vertical-align:-2px; }
.muted { color:var(--muted); } .subtle { color:var(--subtle); }
.num { font-variant-numeric:tabular-nums; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background-color:var(--side); background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='56' viewBox='0 0 56 56'%3E%3Cg fill='none' stroke='%23ffffff' stroke-opacity='.06' stroke-width='1'%3E%3Crect x='16' y='16' width='24' height='24'/%3E%3Crect x='16' y='16' width='24' height='24' transform='rotate(45 28 28)'/%3E%3C/g%3E%3C/svg%3E"); border-right:0; width:256px!important; }
section[data-testid="stSidebar"] > div { padding-top:10px; }
section[data-testid="stSidebar"] * { color:#E6EFEA; }
.side-brand { display:flex; gap:10px; align-items:center; padding:4px 4px 18px; }
.side-brand b { display:block; font-size:15px; letter-spacing:.02em; color:#fff; }
.side-brand small { display:block; font-size:11.5px; color:#9DB8AB; }
.side-label { font-size:10.5px; font-weight:600; letter-spacing:.08em; text-transform:uppercase; color:#7FA393!important; margin:18px 6px 6px; }
section[data-testid="stSidebar"] .stButton button { width:100%; justify-content:flex-start; background:transparent; border:0; border-radius:8px;
  color:#D5E3DB; font-weight:500; font-size:14px; padding:7px 10px; min-height:36px; box-shadow:none; }
section[data-testid="stSidebar"] .stButton button > div { justify-content:flex-start; width:100%; }
section[data-testid="stSidebar"] .st-key-sp_trav button > div, section[data-testid="stSidebar"] .st-key-sp_host button > div { justify-content:center; }
section[data-testid="stSidebar"] .stButton button:hover { background:rgba(255,255,255,.06); color:#fff; }
section[data-testid="stSidebar"] .stButton button[kind="primary"],
section[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] { background:var(--side-2); color:#fff; box-shadow:inset 3px 0 0 #E2334F; }
section[data-testid="stSidebar"] .stButton button p { font-size:14px; }
.side-user { display:flex; gap:10px; align-items:center; margin-top:22px; padding:10px; border:1px solid rgba(255,255,255,.08); border-radius:10px; background:rgba(255,255,255,.03); }
.side-user .av { width:32px; height:32px; font-size:12px; }
.side-user b { font-size:13px; color:#fff; display:block; } .side-user small { font-size:11.5px; color:#9DB8AB; }
.side-note { font-size:11.5px!important; color:#7FA393!important; line-height:1.45; margin:14px 6px 0; }

/* ---------- Topbar ---------- */
.topbar { display:flex; align-items:center; justify-content:space-between; padding:2px 0 14px; border-bottom:1px solid var(--border); margin-bottom:18px; }
.crumbs { font-size:13px; color:var(--muted); display:flex; gap:8px; align-items:center; }
.crumbs b { color:var(--text); font-weight:600; }
.top-right { display:flex; gap:10px; align-items:center; }
.chip { display:inline-flex; gap:7px; align-items:center; padding:6px 11px; border:1px solid var(--border); background:var(--surface); border-radius:999px; font-size:12.5px; color:var(--text); }
.live { width:7px; height:7px; border-radius:50%; background:var(--red); box-shadow:0 0 0 3px var(--red-50); }
.bell { position:relative; width:34px; height:34px; display:grid; place-items:center; border:1px solid var(--border); background:var(--surface); border-radius:9px; color:var(--text); }
.bell i { position:absolute; top:-5px; right:-5px; background:var(--red); color:#fff; font-style:normal; font-size:10px; font-weight:700; min-width:17px; height:17px; border-radius:9px; display:grid; place-items:center; border:2px solid var(--bg); }
.page-head h1 { font-size:24px!important; margin:0 0 2px!important; padding:0!important; }
.page-head p { margin:0 0 16px; color:var(--muted); font-size:14px; }

/* ---------- Surfaces ---------- */
.panel { background:var(--surface); border:1px solid var(--border); border-radius:var(--radius); box-shadow:var(--shadow); }
.panel-h { display:flex; justify-content:space-between; align-items:center; padding:14px 16px; border-bottom:1px solid var(--border); }
.t3 { font-size:15px; font-weight:650; letter-spacing:-.01em; color:var(--text); }
.t4 { font-size:15px; font-weight:650; letter-spacing:-.01em; color:var(--text); }
.panel-h span { font-size:12.5px; color:var(--muted); }
.panel-b { padding:14px 16px; }
.section-h { display:flex; justify-content:space-between; align-items:baseline; margin:22px 0 10px; }
.section-h .t3 { font-size:16px; }
.section-h span { font-size:12.5px; color:var(--muted); }

.kpi { margin-bottom:16px; min-height:74px; background:var(--surface); border:1px solid var(--border); border-radius:var(--radius); padding:14px 16px; box-shadow:var(--shadow); display:flex; gap:12px; align-items:flex-start; }
.kpi .ic { width:34px; height:34px; border-radius:9px; display:grid; place-items:center; flex:none; }
.kpi b { display:block; white-space:nowrap; font-size:21px; font-weight:650; letter-spacing:-.02em; font-variant-numeric:tabular-nums; line-height:1.15; }
.kpi span { font-size:12.5px; color:var(--muted); display:block; line-height:1.35; }
.kpi em { font-style:normal; font-size:11.5px; font-weight:600; color:var(--brand); margin-left:6px; }
.ic.green{background:var(--brand-50);color:var(--brand)} .ic.red{background:var(--red-50);color:var(--red)} .ic.gold{background:var(--gold-50);color:var(--gold)} .ic.blue{background:var(--blue-50);color:var(--blue)}

.badge { display:inline-flex; align-items:center; gap:4px; padding:2px 8px; border-radius:999px; font-size:11.5px; font-weight:600; line-height:18px; white-space:nowrap; }
.badge.neutral{background:#F2EEE8;color:#57514B} .badge.green{background:var(--brand-50);color:var(--brand)} .badge.red{background:var(--red-50);color:var(--red)}
.badge.gold{background:var(--gold-50);color:var(--gold)} .badge.blue{background:var(--blue-50);color:var(--blue)} .badge.rose{background:var(--rose-50);color:var(--rose)}
.badge.solid { background:rgba(255,255,255,.94); color:var(--text); box-shadow:0 1px 2px rgba(0,0,0,.12); }

/* ---------- Villes ---------- */
.city { padding:12px 14px; }
.city-top { display:flex; justify-content:space-between; align-items:baseline; }
.city-top b { font-size:14px; } .city-top span { font-size:13px; font-weight:650; font-variant-numeric:tabular-nums; }
.city small { display:block; font-size:12px; color:var(--muted); margin:2px 0 9px; }
.bar { height:6px; background:#EFEAE3; border-radius:6px; overflow:hidden; } .bar i { display:block; height:100%; border-radius:6px; }

/* ---------- Cartes maisons ---------- */
.dar { background:var(--surface); border:1px solid var(--border); border-radius:var(--radius); overflow:hidden; box-shadow:var(--shadow); margin-bottom:8px; transition:border-color .15s, box-shadow .15s; }
.dar:hover { border-color:var(--border-strong); box-shadow:0 4px 14px rgba(28,25,23,.07); }
.dar.sel { border-color:var(--brand); box-shadow:0 0 0 3px var(--brand-50); }
.dar-img { position:relative; height:132px; background:#E9E2D6; }
.dar-img img, .book-img img, .role-img img { width:100%; height:100%; object-fit:cover; display:block; color:transparent; font-size:0; }
.dar-img .tl { position:absolute; top:9px; left:9px; display:flex; gap:5px; }
.dar-body { padding:11px 13px 12px; }

.loc { font-size:12.5px; color:var(--muted); display:flex; gap:4px; align-items:center; margin:3px 0 8px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.tags { display:flex; gap:5px; flex-wrap:wrap; min-height:22px; }
.dar-foot { display:flex; justify-content:space-between; align-items:center; margin-top:10px; padding-top:10px; border-top:1px solid var(--border); }
.price { font-size:16px; font-weight:650; font-variant-numeric:tabular-nums; } .price small { font-size:12px; color:var(--muted); font-weight:500; }
.avail { font-size:12px; font-weight:600; display:flex; gap:5px; align-items:center; }
.dot { width:7px; height:7px; border-radius:50%; display:inline-block; }

/* ---------- Résumé réservation ---------- */
.book-img { height:150px; border-radius:var(--radius) var(--radius) 0 0; overflow:hidden; background:#E9E2D6; }
.book-img img { width:100%; height:100%; object-fit:cover; display:block; }
.book .t3 { font-size:17px; }
.rows { margin:12px 0 4px; }
.row { display:flex; gap:10px; align-items:flex-start; font-size:13px; padding:6px 0; color:#3F3A35; }
.row .ico { color:var(--subtle); margin-top:1px; }
.lines { border-top:1px dashed var(--border-strong); margin-top:10px; padding-top:10px; }
.line { display:flex; justify-content:space-between; font-size:13px; color:var(--muted); padding:3px 0; font-variant-numeric:tabular-nums; }
.line.total { color:var(--text); font-weight:650; font-size:15px; border-top:1px solid var(--border); margin-top:6px; padding-top:9px; }
.note { font-size:12px; color:var(--muted); display:flex; gap:6px; align-items:center; margin-top:8px; }

/* ---------- Listes ---------- */
.list-row { display:flex; justify-content:space-between; align-items:center; padding:12px 16px; border-bottom:1px solid var(--border); font-size:13.5px; }
.list-row:last-child { border-bottom:0; }
.list-row b { font-weight:600; }
.empty { padding:26px; text-align:center; color:var(--muted); font-size:13.5px; }

/* ---------- Alertes (À faire) ---------- */
.alert { display:flex; gap:12px; padding:12px 16px; border-bottom:1px solid var(--border); align-items:flex-start; }
.alert:last-child { border-bottom:0; }
.alert .ic { width:30px; height:30px; border-radius:8px; display:grid; place-items:center; flex:none; }
.alert b { font-size:13.5px; font-weight:600; display:block; margin-bottom:2px; }
.alert p { margin:0; font-size:12.5px; color:var(--muted); }
.alert .when { margin-left:auto; font-size:11.5px; color:var(--subtle); white-space:nowrap; }

/* ---------- Demandes ---------- */
.req { padding:14px 16px; }
.req-h { display:flex; gap:12px; align-items:flex-start; }
.av { width:38px; height:38px; border-radius:50%; display:grid; place-items:center; color:#fff; font-weight:650; font-size:13px; flex:none; }
.req-h .t4 { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
.meta { display:flex; gap:12px; flex-wrap:wrap; font-size:12.5px; color:var(--muted); margin-top:4px; }
.meta span { display:inline-flex; gap:5px; align-items:center; }
.quote { margin-top:10px; background:var(--surface-2); border:1px solid var(--border); border-radius:10px; padding:10px 12px; font-size:13px; }
.quote .ar { direction:rtl; text-align:right; color:var(--muted); margin-top:4px; font-size:13px; }
.req-total { margin-left:auto; text-align:right; font-weight:650; font-variant-numeric:tabular-nums; font-size:15px; }
.req-total small { display:block; font-size:11.5px; color:var(--muted); font-weight:500; }
.blocked { border-color:#F0CDD3; background:#FFF8F9; }

/* ---------- Calendrier ---------- */
.cal { display:grid; grid-template-columns:78px repeat(7, 1fr); gap:5px; font-size:12px; align-items:center; }
.cal .hd { text-align:center; color:var(--muted); font-weight:600; font-size:11.5px; }
.cal .hd small { display:block; font-weight:500; color:var(--subtle); }
.cal .room { color:var(--text); font-weight:600; }
.cell { height:30px; border-radius:7px; display:grid; place-items:center; font-size:11px; font-weight:650; }
.cell.free { border:1px dashed var(--border-strong); color:var(--subtle); }
.cell.booked { background:var(--brand); color:#fff; } .cell.pending { background:var(--gold-50); color:var(--gold); border:1px solid #F2C4CC; }
.legend { display:flex; gap:14px; font-size:11.5px; color:var(--muted); margin-top:12px; }
.legend span { display:inline-flex; gap:5px; align-items:center; } .legend i { width:10px; height:10px; border-radius:3px; display:inline-block; }

/* ---------- Tableau ---------- */
.tbl { width:100%; border-collapse:collapse; font-size:13px; }
.tbl th { text-align:left; font-weight:600; color:var(--muted); font-size:12px; padding:10px 14px; border-bottom:1px solid var(--border); background:var(--surface-2); }
.tbl td { padding:11px 14px; border-bottom:1px solid var(--border); }
.tbl tr:last-child td { border-bottom:0; }
.tbl td.us, .tbl th.us { background:var(--brand-50); color:var(--brand); font-weight:600; }

/* ---------- Pourquoi ---------- */
.step { padding:16px; height:100%; }
.step .n { width:26px; height:26px; border-radius:50%; background:var(--brand-50); color:var(--brand); display:grid; place-items:center; font-size:12px; font-weight:700; margin-bottom:10px; }
.step .t4 { margin:0 0 4px; }
.step p { font-size:13px; color:var(--muted); margin:0; line-height:1.5; }
.step small { font-size:11.5px; font-weight:600; color:var(--subtle); text-transform:uppercase; letter-spacing:.05em; }
.pipe { display:flex; gap:0; align-items:stretch; }
.pipe .st { flex:1; padding:14px; border-right:1px solid var(--border); }
.pipe .st:last-child { border-right:0; }
.pipe .st b { display:flex; gap:7px; align-items:center; font-size:13.5px; margin-bottom:4px; }
.pipe .st p { font-size:12.5px; color:var(--muted); margin:0; }

/* ---------- Boutons ---------- */
.stButton > button, .stFormSubmitButton > button { border-radius:9px; font-weight:600; font-size:13.5px; min-height:38px; box-shadow:var(--shadow); }
.main .stButton > button[kind="secondary"], [data-testid="stBaseButton-secondary"] { background:var(--surface); border:1px solid var(--border-strong); color:var(--text); }
[data-testid="stBaseButton-secondary"]:hover { border-color:var(--brand); color:var(--brand); background:var(--surface); }
[data-testid="stBaseButton-primary"], .stFormSubmitButton > button { background:var(--brand); border:1px solid var(--brand); color:#fff; }
[data-testid="stBaseButton-primary"]:hover, .stFormSubmitButton > button:hover { background:var(--brand-600); border-color:var(--brand-600); color:#fff; }
[data-testid="stBaseButton-primary"]:disabled { background:#C9C2B8; border-color:#C9C2B8; }

/* ---------- Champs ---------- */
div[data-baseweb="select"] > div, div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input, textarea {
  background:var(--surface)!important; border-color:var(--border-strong)!important; border-radius:9px!important; color:var(--text)!important; }
div[data-testid="stTextInput"] input:focus { border-color:var(--brand)!important; box-shadow:0 0 0 3px var(--brand-50)!important; }
[data-testid="stForm"] { background:var(--surface); border:1px solid var(--border); border-radius:var(--radius); padding:18px; box-shadow:var(--shadow); }

/* ---------- Rafiq (déroulé de la version de Basma) ---------- */
.rq-head { display:flex; gap:10px; align-items:center; padding:12px; margin-bottom:10px; background:var(--surface); border:1px solid var(--border);
  border-radius:15px; box-shadow:var(--shadow); border-top:3px solid var(--red); }
.rq-head b { font-size:14px; display:block; letter-spacing:.02em; }
.rq-head small { font-size:12px; color:var(--muted); display:flex; gap:6px; align-items:center; }
.online { width:7px; height:7px; border-radius:50%; background:#22A36B; display:inline-block; }
.st-key-rqchat, [data-testid="stVerticalBlockBorderWrapper"]:has(.rq-chat), [data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-rqchat) { background:var(--surface); border-color:var(--border)!important; border-radius:15px!important; box-shadow:var(--shadow); }
.bubble { clear:both; width:fit-content; max-width:88%; margin:7px 0; padding:10px 12px; border-radius:14px; font-size:13.5px; line-height:1.5; }
.bubble.user { float:right; background:var(--red); color:#fff; text-align:right; }
.bubble.agent { float:left; background:#F6F2EC; border:1px solid var(--border); }
.bubble .who { display:block; font-size:11px; font-weight:600; color:var(--muted); margin-bottom:4px; }
.bubble.blocked { border-color:#F0CDD3; background:#FFF5F6; } .bubble.blocked .who { color:var(--red); }
.bubble .fr { display:block; font-size:11px; color:var(--muted); margin-top:7px; }
.rq-empty { text-align:center; padding:60px 12px; color:var(--muted); font-size:13px; }
.rq-empty b { display:block; color:var(--text); font-size:14px; margin:10px 0 4px; }
div[data-testid="stTextInput"]:has(input[aria-label="Message à Rafiq"]) input { min-height:58px; border-radius:20px!important; border:1px solid var(--red)!important; font-size:15px!important; padding:0 18px!important; }
div[data-testid="stAudioInput"] { min-height:58px; position:relative; }
div[data-testid="stAudioInput"] button { min-height:58px!important; min-width:58px!important; border-radius:15px!important; border-color:var(--red)!important; }
.st-key-send_traveler button, .st-key-send_host button { width:58px!important; min-width:58px!important; height:58px!important; min-height:58px!important; padding:0!important;
  border-radius:50%!important; font-size:22px!important; line-height:1!important; background:var(--red)!important; color:#fff!important; border-color:var(--red)!important; }

/* ---------- Accueil ---------- */
.hero { display:grid; grid-template-columns:1.25fr 1fr; gap:36px; align-items:center; padding:30px 0 26px; }
.eyebrow { display:inline-flex; gap:8px; align-items:center; font-size:12px; font-weight:600; color:var(--brand); background:var(--brand-50); padding:5px 10px; border-radius:999px; }
.hero h1 { font-size:42px!important; line-height:1.08!important; letter-spacing:-.025em; margin:14px 0 12px!important; padding:0!important; }
.hero p.lead { font-size:16px; color:var(--muted); line-height:1.6; margin:0 0 18px; max-width:560px; }
.proof { display:flex; gap:22px; } .proof div b { display:block; font-size:20px; font-weight:650; } .proof div span { font-size:12.5px; color:var(--muted); }
.hero-card { padding:18px; }
.hero-card .msg { display:flex; gap:10px; margin:10px 0; } .hero-card .msg div { background:var(--surface-2); border:1px solid var(--border); border-radius:12px; padding:9px 12px; font-size:13px; }
.hero-card .msg.me { justify-content:flex-end; } .hero-card .msg.me div { background:var(--brand); color:#fff; border-color:var(--brand); }
.role { overflow:hidden; }
.role-img { height:170px; background:#E9E2D6; } .role-img img { width:100%; height:100%; object-fit:cover; display:block; }
.role-b { padding:18px; }
.role-b .t3 { font-size:18px; margin:0 0 3px; }
.role-b ul { list-style:none; padding:0; margin:12px 0 0; } .role-b li { display:flex; gap:8px; align-items:center; font-size:13.5px; padding:4px 0; color:#3F3A35; }
.role-b li .ico { color:var(--brand); }
.foot { margin-top:26px; font-size:12px; color:var(--subtle); }
@media (max-width:1100px) { .hero { grid-template-columns:1fr; } }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

for key, val in {"space": None, "trav_page": "Maisons", "host_page": "Tableau de bord", "selected_dar": None,
                 "chats": {"voy": [], "hote": []}, "histories": {"voy": [], "hote": []}, "interests": [], "decisions": {},
                 "audio_nonce": {"voy": 0, "hote": 0}, "pending_text": {}, "pending_audio": {}}.items():
    st.session_state.setdefault(key, val)


# --------------------------------------------------------------------------------------
# Logique (messages, voix) — inchangée
# --------------------------------------------------------------------------------------
def page(space, name):
    st.session_state["host_page" if space == "host" else "trav_page"] = name
    st.rerun()

def french_note(text):
    """Extrait une traduction déjà fournie par l'agent hôte, sans l'afficher en gros."""
    match = re.search(r"\((?:FR|Translate|Traduction)\s*:[^)]+\)", text, re.IGNORECASE | re.DOTALL)
    return match.group(0) if match else ""


def handle_message(text, profile, from_voice, space, reply_out_loud=False):
    """Chemin unique pour les messages tapés et les enregistrements."""
    chat_key = "hote" if space == "host" else "voy"
    st.session_state.chats[chat_key].append({"role":"user", "content":text})
    try:
        with st.spinner("Rafiq réfléchit…"):
            out = run_diyafa_agent(
                text, profile, history=st.session_state.histories[chat_key],
                interests=st.session_state.interests
            )
        st.session_state.histories[chat_key] = out["history"]
        reply = out["reply"]
        note = ""
        if space == "host":
            note = french_note(reply) if SHOW_FR_UNDER_DARIJA else ""
            reply = in_darija(reply.replace(note, "").strip(), text)
        st.session_state.chats[chat_key].append(
            {"role":"assistant","content":reply,"agent":out["agent"],"blocked":out.get("blocked",False),"fr_note":note}
        )
    except Exception:
        fallback = "سمح ليا، عاود حاول من فضلك." if space == "host" else "Marhba ! Je peux chercher une Dar, préparer une réservation et traduire votre message. Dites-moi votre ville et vos dates."
        st.session_state.chats[chat_key].append({"role":"assistant","content":fallback,"agent":"Rafiq","fr_note":""})
    answer = st.session_state.chats[chat_key][-1]
    if (from_voice or reply_out_loud) and not answer.get("blocked"):
        try:
            from voice import speak
            answer["audio"] = speak(answer["content"])
        except Exception as error:
            answer["voice_error"] = str(error)


def queue_text(space):
    value = st.session_state.get("composer_"+space, "").strip()
    if value:
        st.session_state.pending_text[space] = value
        st.session_state["composer_"+space] = ""


def queue_audio(space):
    audio = st.session_state.get("audio_"+space+"_"+str(st.session_state.audio_nonce["hote" if space == "host" else "voy"]))
    if audio is not None:
        st.session_state.pending_audio[space] = (audio.getvalue(), audio.name or "voix.wav")


# --------------------------------------------------------------------------------------
# Mise en page
# --------------------------------------------------------------------------------------
def sidebar(space):
    host = space == "host"
    with st.sidebar:
        st.markdown(f'<div class="side-brand">{LOGO}<div><b>DAR DIYAFA</b><small>دار الضيافة · Mondial 2030</small></div></div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        with a:
            if st.button("Voyageur", key="sp_trav", type="secondary" if host else "primary", use_container_width=True):
                st.session_state.space = "traveler"; st.rerun()
        with b:
            if st.button("Hôte", key="sp_host", type="primary" if host else "secondary", use_container_width=True):
                st.session_state.space = "host"; st.rerun()
        st.markdown(f'<div class="side-label">{"Espace hôte" if host else "Espace voyageur"}</div>', unsafe_allow_html=True)
        current = st.session_state.host_page if host else st.session_state.trav_page
        for name, ico in (HOST_NAV if host else TRAVELER_NAV):
            label = name + ("  ·  2" if host and name == "Demandes" else "")
            if st.button(label, key=f"nav_{space}_{name}", icon=ico, type="primary" if current == name else "secondary", use_container_width=True):
                page(space, name)
        who = ("LK", "#0F6B45", "Lalla Khadija", "Hôte · Dar Lalla Khadija") if host else ("LU", "#B3122E", "Lucía", "Voyageuse · Madrid")
        st.markdown(f'<div class="side-user"><div class="av" style="background:{who[1]}">{who[0]}</div><div><b>{who[2]}</b><small>{who[3]}</small></div></div>'
                    '', unsafe_allow_html=True)


def topbar(space, title):
    try:
        n = len(db.list_notifications("Lucía")) if space == "traveler" else 2
    except Exception:
        n = 0
    bell = f'<div class="bell">{icon("bell", 16)}{"<i>"+str(n)+"</i>" if n else ""}</div>'
    st.markdown(f'<div class="topbar"><div class="crumbs">DAR DIYAFA <span class="subtle">/</span> <b>{esc(title)}</b></div>'
                f'<div class="top-right"><span class="chip"><span class="live"></span>Maroc – Espagne · Casablanca · ce soir 21:00</span>{bell}</div></div>',
                unsafe_allow_html=True)


def page_head(title, sub):
    st.markdown(f'<div class="page-head"><h1>{esc(title)}</h1><p>{esc(sub)}</p></div>', unsafe_allow_html=True)


def kpis(items):
    for col, (ico, tone, value, label, extra) in zip(st.columns(len(items)), items):
        col.markdown(f'<div class="kpi"><div class="ic {tone}">{icon(ico, 17)}</div><div><b>{value}</b><span>{label}</span>'
                     f'{"<em>"+extra+"</em>" if extra else ""}</div></div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------------------
# Accueil
# --------------------------------------------------------------------------------------
def welcome():
    st.markdown('<style>section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"]{display:none}</style>', unsafe_allow_html=True)
    st.markdown(f'<div class="topbar"><div class="crumbs" style="gap:10px">{LOGO}<b style="font-size:15px">DAR DIYAFA</b><span class="subtle">دار الضيافة</span></div>'
                f'<div class="top-right"><span class="chip"><span class="live"></span>Coupe du Monde 2030 · Maroc</span></div></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><div>'
        f'<span class="eyebrow">{icon("home", 13)}Hébergement chez l’habitant vérifié</span>'
        '<h1>Quand les hôtels sont complets, une famille marocaine ouvre sa porte.</h1>'
        '<p class="lead">DAR DIYAFA relie les supporters du Mondial à des familles marocaines vérifiées. Rafiq, notre guide IA, parle votre langue, '
        'trouve la maison qui vous ressemble et verrouille votre chambre : jamais vendue deux fois.</p>'
        '<div class="proof"><div><b class="num">600 DH</b><span>prix plafond les soirs de match</span></div>'
        '<div><b>4 langues</b><span>Darija, français, anglais, espagnol</span></div><div><b class="num">0</b><span>double réservation</span></div></div>'
        '</div>'
        f'<div class="panel hero-card"><div style="display:flex;gap:10px;align-items:center">{RAFIQ.format(s=38)}<div><b style="font-size:14px">Rafiq · رفيق</b>'
        '<div class="muted" style="font-size:12px;display:flex;gap:6px;align-items:center"><span class="online"></span>Guide DAR DIYAFA</div></div></div>'
        '<div class="msg me"><div>Hotel completo en Casa. Busco una Dar 100 % mujeres cerca del estadio.</div></div>'
        '<div class="msg"><div>¡Claro, Lucía! Dar Lalla Khadija, en Maârif, a 1,4 km del estadio: 420 DH la noche, comida casera incluida. ¿Te la reservo?</div></div>'
        '<div class="msg me"><div>Sí, 2 noches.</div></div>'
        f'<div class="msg"><div>{icon("lock", 13, "#0F6B45")} Chambre verrouillée pour toi. Khadija t’attend demain.</div></div>'
        '</div></div>', unsafe_allow_html=True)
    a, b = st.columns(2, gap="large")
    roles = [
        (a, "Riad Yasmine", "Je suis voyageur", "Supporter, touriste ou famille en voyage",
         ["Trouver une Dar vérifiée près du stade", "Réserver des expériences culturelles", "Parler à la famille dans ma langue, SOS 24h/24"],
         "Entrer dans l’espace voyageur", "traveler"),
        (b, "Dar Lalla Khadija", "Je suis une famille hôte", "J’accueille des voyageurs chez moi",
         ["Voir qui veut venir, accepter ou refuser", "Suivre mes revenus et mon calendrier", "Tout gérer en Darija, à l’écrit ou à la voix"],
         "Entrer dans l’espace hôte", "host"),
    ]
    for col, img, title, sub, items, cta, target in roles:
        with col:
            lis = "".join(f'<li>{icon("check", 15)}{esc(x)}</li>' for x in items)
            st.markdown(f'<div class="panel role"><div class="role-img"><img src="{esc(DAR_IMAGES[img])}" alt=""></div>'
                        f'<div class="role-b"><div class="t3">{title}</div><span class="muted" style="font-size:13.5px">{sub}</span><ul>{lis}</ul></div></div>', unsafe_allow_html=True)
            if st.button(cta, key="go_" + target, type="primary", icon=":material/arrow_forward:", use_container_width=True):
                st.session_state.space = target; st.rerun()
    st.markdown('<p class="foot">Prototype DAR DIYAFA — Codex AI Hackathon 2026 · données fictives · agents OpenAI (orchestrateur, handoffs, outils, garde-fous).</p>', unsafe_allow_html=True)


# --------------------------------------------------------------------------------------
# Panneau Rafiq
# --------------------------------------------------------------------------------------
def agent(space):
    """Panneau Rafiq : même déroulé que la version de Basma (en-tête, langue et profil, voix, conversation, saisie)."""
    host = space == "host"
    chat_key = "hote" if host else "voy"
    profile = "hote" if host else st.session_state.get("profile", "femme")
    # 1. En-tête
    st.markdown(f'<div class="rq-head">{RAFIQ.format(s=46)}<div><b>RAFIQ · رفيق</b><small><span class="online"></span>'
                f'{"Assistant de la famille hôte" if host else "Votre guide"}</small></div></div>', unsafe_allow_html=True)
    # 2. Langue + profil, puis voix
    a, b = st.columns(2)
    with a:
        st.selectbox("Langue", ["Darija", "Français", "Español"] if host else ["Español", "Français", "English", "Darija"],
                     label_visibility="collapsed", key="language" + space)
    with b:
        if host:
            st.selectbox("Profil", ["hote"], format_func=PROFILES.get, label_visibility="collapsed")
        else:
            profile = st.selectbox("Profil", ["femme", "homme", "famille"], format_func=PROFILES.get, label_visibility="collapsed", key="profile")
    voice_on = st.toggle("🔊 Rafiq répond à voix haute", key="voice_" + space)
    if str(st.query_params.get("demo", "0")) == "1":
        with st.expander("Démos jury"):
            for label, prompt in (DEMOS_HOTE if host else DEMOS_VOY).items():
                if st.button(label, key="demo_" + space + label, use_container_width=True):
                    handle_message(prompt, profile, False, space, voice_on); st.rerun()
    # 3. Conversation
    try:
        chat_box = st.container(height=440, border=True, key="rqchat")
    except TypeError:  # anciennes versions de Streamlit
        chat_box = st.container(height=440, border=True)
    with chat_box:
        st.markdown('<div class="rq-chat">', unsafe_allow_html=True)
        if not st.session_state.chats[chat_key]:
            hint = "Dites-lui en Darija : « 3ndi bit f Maarif b 450 dh »" if host else "Écrivez-lui dans votre langue : ville, dates, budget, envies."
            st.markdown(f'<div class="rq-empty">{RAFIQ.format(s=46)}<b>Salam, ana Rafiq !</b>{hint}</div>', unsafe_allow_html=True)
        for message in st.session_state.chats[chat_key]:
            user = message["role"] == "user"
            content = html.escape(message["content"]).replace("\n", "<br>")
            who = "" if user else '<span class="who">' + esc(message.get("agent", "Rafiq")) + '</span>'
            note = '<span class="fr">' + esc(message["fr_note"]) + '</span>' if message.get("fr_note") else ""
            cls = "user" if user else "agent" + (" blocked" if message.get("blocked") else "")
            st.markdown(f'<div class="bubble {cls}">{who}{content}{note}</div><div style="clear:both"></div>', unsafe_allow_html=True)
            if message.get("audio"):
                st.audio(message["audio"], format="audio/mp3", autoplay=message is st.session_state.chats[chat_key][-1])
            if message.get("voice_error"):
                st.caption("Voix indisponible : " + message["voice_error"])
        st.markdown('<div id="rafiq-chat-end"></div></div>', unsafe_allow_html=True)
        components.html("""<script>
const end = window.parent.document.getElementById("rafiq-chat-end");
if (end) { let parent = end.parentElement; while (parent && parent.scrollHeight <= parent.clientHeight) parent = parent.parentElement; if (parent) parent.scrollTop = parent.scrollHeight; }
</script>""", height=0)
    # 4. Saisie : texte, micro, envoyer
    text_col, mic_col, send_col = st.columns([3.6, 1.5, 1.1], vertical_alignment="center", gap="small")
    with text_col:
        st.text_input("Message à Rafiq", placeholder="✍️  Écrivez à Rafiq…", label_visibility="collapsed",
                      key="composer_" + space, on_change=queue_text, args=(space,))
    with mic_col:
        audio_key = "audio_" + space + "_" + str(st.session_state.audio_nonce[chat_key])
        st.audio_input("Micro", label_visibility="collapsed", key=audio_key, on_change=queue_audio, args=(space,))
    with send_col:
        if st.button("➤", key="send_" + space, help="Envoyer le message"):
            queue_text(space)
    pending_audio = st.session_state.pending_audio.pop(space, None)
    pending_text = st.session_state.pending_text.pop(space, None)
    if pending_audio:
        recording, filename = pending_audio
        try:
            from voice import transcribe
            with st.spinner("Rafiq écoute…"):
                spoken_text = transcribe(recording, filename)
            handle_message(spoken_text, profile, True, space, voice_on)
        except Exception as error:
            st.error("Micro indisponible : " + str(error))
        finally:
            st.session_state.audio_nonce[chat_key] += 1
        st.rerun()
    if pending_text:
        handle_message(pending_text, profile, False, space, voice_on)
        st.rerun()


# --------------------------------------------------------------------------------------
# Espace voyageur
# --------------------------------------------------------------------------------------
def city_strip():
    cols = st.columns(4)
    for col, (town, match, when, pct) in zip(cols, CITIES):
        color = "#B3122E" if pct >= 90 else "#B7790A" if pct >= 60 else "#0F6B45"
        col.markdown(f'<div class="panel city"><div class="city-top"><b>{town}</b><span style="color:{color}">{pct} %</span></div>'
                     f'<small>{match} · {when} · hôtels occupés</small><div class="bar"><i style="width:{pct}%;background:{color}"></i></div></div>',
                     unsafe_allow_html=True)


def dar_card(dar, selected):
    packs = json.loads(dar.packs)
    tone = CATEGORY_TONE.get(dar.category, "neutral")
    free = int(dar.rooms_free)
    avail = (f'<span class="avail" style="color:#0F6B45"><span class="dot" style="background:#22A36B"></span>{free} libre{"s" if free > 1 else ""}</span>'
             if free else '<span class="avail" style="color:#B3122E"><span class="dot" style="background:#B3122E"></span>Complet</span>')
    tags = "".join(badge(p, "neutral") for p in packs[:2]) + (badge(f"+{len(packs)-2}", "neutral") if len(packs) > 2 else "")
    st.markdown(
        f'<div class="dar{" sel" if selected else ""}"><div class="dar-img"><img src="{esc(DAR_IMAGES.get(dar["name"], ""))}" alt="Photo de {esc(dar["name"])}" loading="lazy">'
        f'<div class="tl"><span class="badge solid">{esc(dar.category)}</span></div></div>'
        f'<div class="dar-body"><div class="t4">{esc(dar["name"])}</div><div class="loc">{icon("pin", 13)}{esc(dar.district)} · {dar.km:g} km</div>'
        f'<div class="tags">{tags}</div><div class="dar-foot"><span class="price">{dar.price} DH <small>/ nuit</small></span>{avail}</div></div></div>',
        unsafe_allow_html=True)
    if st.button("Sélectionnée" if selected else "Voir la maison", key="dar" + str(dar.id), use_container_width=True,
                 type="primary" if selected else "secondary", disabled=selected):
        st.session_state.selected_dar = int(dar.id); st.rerun()


def booking_panel(dars):
    did = st.session_state.selected_dar or int(dars.iloc[0].id)
    d = dars[dars.id == did].iloc[0]
    packs = json.loads(d.packs)
    tone = CATEGORY_TONE.get(d.category, "neutral")
    st.markdown(
        f'<div class="panel book"><div class="book-img"><img src="{esc(DAR_IMAGES.get(d["name"], ""))}" alt=""></div><div class="panel-b">'
        f'<div style="display:flex;gap:6px;margin-bottom:8px">{badge(d.category, tone)}{badge("Identité vérifiée", "green", "shield")}</div>'
        f'<div class="t3">{esc(d["name"])}</div><div class="loc" style="margin-bottom:0">{icon("pin", 13)}{esc(d.city)} · {esc(d.district)}</div>'
        f'<div class="rows"><div class="row">{icon("users", 15)}<span>Accueil par <b>{esc(d.host)}</b></span></div>'
        f'<div class="row">{icon("globe", 15)}<span>Langues : {esc(d.languages)}</span></div>'
        f'<div class="row">{icon("clock", 15)}<span>{esc(d.rules)}</span></div>'
        f'<div class="row">{icon("shield", 15)}<span>SOS 24h/24 · famille payée après le séjour</span></div></div></div></div>',
        unsafe_allow_html=True)
    selected = st.pills("Packs culturels · 120 DH chacun", packs, selection_mode="multi", default=packs[:1], key="packs" + str(d.id)) or []
    nights = 2
    total = int(d.price) * nights + 120 * len(selected)
    st.markdown(
        f'<div class="lines"><div class="line"><span>{d.price} DH × {nights} nuits</span><span>{int(d.price) * nights} DH</span></div>'
        f'<div class="line"><span>Packs culturels ({len(selected)})</span><span>{120 * len(selected)} DH</span></div>'
        f'<div class="line total"><span>Total</span><span>{total} DH</span></div></div>', unsafe_allow_html=True)
    full = int(d.rooms_free) == 0
    if st.button("Complet ce soir" if full else "Réserver avec Rafiq", key="book" + str(d.id), type="primary",
                 icon=":material/lock:", disabled=full, use_container_width=True):
        r = db.book(int(d.id), "Lucía", "femme", nights, selected, checkin="2026-06-12")
        if r["ok"]:
            st.success("Réservation confirmée chez " + r["dar"] + " · " + str(r["total"]) + " DH")
            handle_message("Je viens de réserver " + d["name"] + " pour 2 nuits.", "femme", False, "traveler")
        else:
            st.error(r["error"])
    st.markdown(f'<div class="note">{icon("lock", 13)}La chambre est verrouillée dès la réservation : jamais vendue deux fois.</div>', unsafe_allow_html=True)


def bookings_list(bks, title=True):
    if title:
        st.markdown('<div class="section-h"><div class="t3">Mes réservations</div><span>paiement versé à l’hôte après le séjour</span></div>', unsafe_allow_html=True)
    if bks.empty:
        st.markdown(f'<div class="panel empty">{icon("calendar", 22, "#A39C95")}<br>Aucune réservation pour l’instant. Choisissez une maison, puis réservez avec Rafiq.</div>', unsafe_allow_html=True)
        return
    rows = ""
    for _, b in bks.iterrows():
        tone = {"confirmed": "green", "pending": "gold", "refused": "red"}.get(b.status, "neutral")
        label = {"confirmed": "Confirmée", "pending": "En attente", "refused": "Refusée"}.get(b.status, b.status)
        packs = ", ".join(json.loads(b.packs)) if b.packs else ""
        rows += (f'<div class="list-row"><div><b>{esc(b.maison)}</b> <span class="muted">· {esc(b.ville)}</span><br>'
                 f'<span class="muted" style="font-size:12.5px">Arrivée {esc(b.checkin)} · {b.nights} nuits{" · "+esc(packs) if packs else ""}</span></div>'
                 f'<div style="display:flex;gap:14px;align-items:center">{badge(label, tone)}<b class="num">{b.total} DH</b></div></div>')
    st.markdown(f'<div class="panel">{rows}</div>', unsafe_allow_html=True)


def houses(dars, bks):
    page_head("Maisons disponibles", "Des familles marocaines vérifiées, près des stades, au prix juste.")
    kpis([("home", "green", str(len(dars)), "maisons vérifiées", ""),
          ("bed", "blue", str(int(dars.rooms_free.sum())), "chambres libres ce soir", ""),
          ("scale", "red", "600 DH", "prix maximum les soirs de match", "")])
    st.markdown('<div class="section-h"><div class="t3">Trouver une maison</div></div>', unsafe_allow_html=True)
    a, b, c = st.columns([1, 1.9, 1.1])
    with a:
        city = st.selectbox("Ville", ["Toutes les villes"] + sorted(dars.city.unique()), label_visibility="collapsed")
    with b:
        cat = st.segmented_control("Catégorie", ["Toutes", "100% Femmes", "100% Hommes", "Famille"], default="Toutes", label_visibility="collapsed",
                                  format_func=lambda x: x.replace("100% ", "")) or "Toutes"
    with c:
        exp = st.selectbox("Expérience", ["Toutes les expériences", "Repas maison", "Visite souk", "Hammam"], label_visibility="collapsed")
    view = dars.copy()
    if city != "Toutes les villes": view = view[view.city == city]
    if cat != "Toutes": view = view[view.category == cat]
    if exp != "Toutes les expériences": view = view[view.packs.apply(lambda x: exp in json.loads(x))]
    left, right = st.columns([2.05, 1], gap="medium")
    sel = st.session_state.selected_dar or int(dars.iloc[0].id)
    with left:
        st.markdown(f'<div class="section-h" style="margin-top:6px"><div class="t3">{len(view)} maison{"s" if len(view) > 1 else ""}</div><span>triées par distance du stade</span></div>', unsafe_allow_html=True)
        if view.empty:
            st.markdown('<div class="panel empty">Aucune maison ne correspond à ces filtres.</div>', unsafe_allow_html=True)
        cs = st.columns(3)
        for n, (_, d) in enumerate(view.sort_values("km").iterrows()):
            with cs[n % 3]:
                dar_card(d, int(d.id) == sel)
    with right:
        st.markdown('<div class="section-h" style="margin-top:6px"><div class="t3">Votre séjour</div><span>2 nuits</span></div>', unsafe_allow_html=True)
        booking_panel(dars)


def why():
    page_head("Pourquoi DAR DIYAFA ?", "L’histoire, les problèmes des plateformes actuelles, et notre réponse.")
    stories = [("La veille du match", "Lucía, 23 ans, Madrid", "Elle a son billet pour Maroc–Espagne à Casablanca. Les hôtels sont complets et les prix explosent."),
               ("Pendant ce temps, à Maârif", "Lalla Khadija, 54 ans", "Une chambre vide depuis le mariage de sa fille. Elle aimerait accueillir, mais ne parle que la Darija."),
               ("Avec DAR DIYAFA", "Rafiq les réunit", "Lucía parle à Rafiq en espagnol ; il connaît ses goûts, propose Dar Lalla Khadija et verrouille la chambre.")]
    for i, (col, (top_, title, body)) in enumerate(zip(st.columns(3), stories), 1):
        col.markdown(f'<div class="panel step"><div class="n">{i}</div><small>{top_}</small><div class="t4">{title}</div><p>{body}</p></div>', unsafe_allow_html=True)
    rows = [("Une chambre = une seule réservation", "Risque si publiée sur plusieurs sites", "Informel", "Inventaire unique + verrou"),
            ("Prix juste les soirs de match", "Prix libres", "Gratuit, sans revenu", "Plafond 600 DH, vérifié par l’IA"),
            ("Vivre chez une vraie famille", "Rarement", "Oui", "Oui, avec packs culturels"),
            ("Catégories vérifiées", "Non", "Non", "100 % Femmes / Hommes / Famille"),
            ("Darija et traduction", "Non", "Non", "Traduction écrite et vocale")]
    body = "".join(f'<tr><td><b>{a}</b></td><td class="muted">{b}</td><td class="muted">{c}</td><td class="us">{icon("check", 13)} {d}</td></tr>' for a, b, c, d in rows)
    st.markdown('<div class="section-h"><div class="t3">Comparaison</div><span>plateformes actuelles et DAR DIYAFA</span></div>'
                f'<div class="panel" style="overflow:hidden"><table class="tbl"><tr><th>Critère</th><th>Airbnb</th><th>Couchsurfing</th><th class="us">DAR DIYAFA</th></tr>{body}</table></div>',
                unsafe_allow_html=True)
    benefits = [("lock", "green", "Je ne dors pas dehors", "Ma chambre est verrouillée pour moi seul·e."),
                ("scale", "gold", "Je paie le prix juste", "Plafond des soirs de match, paiement protégé."),
                ("cup", "red", "Je vis le vrai Maroc", "Thé d’accueil, tajine, hammam, souk."),
                ("shield", "blue", "Je suis en sécurité", "Identités vérifiées, SOS 24h/24.")]
    st.markdown('<div class="section-h"><div class="t3">Ce que gagne le voyageur</div></div>', unsafe_allow_html=True)
    for col, (ico, tone, t, b) in zip(st.columns(4), benefits):
        col.markdown(f'<div class="kpi"><div class="ic {tone}">{icon(ico, 17)}</div><div><b style="font-size:14.5px">{t}</b><span>{b}</span></div></div>', unsafe_allow_html=True)
    steps = [("mic", "Voix → texte", "Darija, français, espagnol ou anglais."), ("route", "Orchestrateur", "Comprend la demande et confie au bon agent."),
             ("users", "Agents spécialisés", "Match, réservation, hôte Darija, traduction."), ("ban", "Garde-fous", "Prix, profil, chambre déjà verrouillée."),
             ("volume", "Texte → voix", "Rafiq répond dans la langue de la personne.")]
    pipe = "".join(f'<div class="st"><b>{icon(i, 15, "#0F6B45")}{t}</b><p>{b}</p></div>' for i, t, b in steps)
    st.markdown(f'<div class="section-h"><div class="t3">Où est l’IA ?</div><span>5 agents OpenAI + la voix</span></div><div class="panel pipe">{pipe}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------------------
# Espace hôte
# --------------------------------------------------------------------------------------
def request(d, actions=True):
    decision = st.session_state.decisions.get(d["id"])
    status = badge("Acceptée", "green", "check") if decision == "yes" else badge("Refusée poliment", "neutral") if decision else badge("En attente", "gold")
    packs = "".join(badge(p, "neutral") for p in d["packs"])
    quote = "" if decision else f'<div class="quote">« {esc(d["msg"])} »<div class="ar">{esc(d["ar"])}</div></div>'
    st.markdown(
        f'<div class="panel req" style="margin-bottom:8px"><div class="req-h"><div class="av" style="background:{d["c"]}">{d["i"]}</div><div style="flex:1">'
        f'<div class="t4">{esc(d["name"])} {badge("Identité vérifiée", "green", "shield")} {status}</div>'
        f'<div class="meta"><span>{icon("globe", 13)}{esc(d["country"])}</span><span>{icon("calendar", 13)}{esc(d["when"])} · {d["nights"]} nuits</span>'
        f'<span>{icon("trophy", 13)}{esc(d["match"])}</span></div><div class="tags" style="margin-top:8px">{packs}</div></div>'
        f'<div class="req-total">{d["total"]}<small>total du séjour</small></div></div>{quote}</div>', unsafe_allow_html=True)
    if actions and not decision:
        x, y, _ = st.columns([1.6, 1.8, 2.2])
        if x.button("Accepter", key="yes" + d["id"], type="primary", icon=":material/check:", use_container_width=True):
            st.session_state.decisions[d["id"]] = "yes"; st.rerun()
        if y.button("Refuser poliment", key="no" + d["id"], use_container_width=True):
            st.session_state.decisions[d["id"]] = "no"; st.rerun()


def blocked_request():
    st.markdown(
        f'<div class="panel req blocked"><div class="req-h"><div class="av" style="background:#8A8F9C">MB</div><div style="flex:1">'
        f'<div class="t4">Marco B. {badge("Bloqué automatiquement", "red", "ban")}</div>'
        f'<div class="meta"><span>{icon("users", 13)}Voyageur (homme) · votre maison est 100 % Femmes</span></div>'
        f'<div class="quote" style="background:#fff">Le garde-fou a refusé cette demande et proposé une Dar 100 % Hommes à proximité. Vous n’avez rien à faire.</div></div></div></div>',
        unsafe_allow_html=True)


def calendar_panel():
    days = [("Ven", "12"), ("Sam", "13"), ("Dim", "14"), ("Lun", "15"), ("Mar", "16"), ("Mer", "17"), ("Jeu", "18")]
    plan = {"Chambre 1": ["booked:EM", "booked:EM", "pending:AB", "pending:AB", "pending:AB", "free", "free"],
            "Chambre 2": ["booked:NO", "booked:NO", "booked:NO", "free", "free", "pending:SR", "pending:SR"]}
    head = '<div></div>' + "".join(f'<div class="hd">{d}<small>{n} juin</small></div>' for d, n in days)
    body = ""
    for room, cells in plan.items():
        body += f'<div class="room">{room}</div>'
        for c in cells:
            kind, _, who = c.partition(":")
            body += f'<div class="cell {kind}">{who}</div>'
    legend = ('<div class="legend"><span><i style="background:#0F6B45"></i>Confirmé</span>'
              '<span><i style="background:#FCEDEF;border:1px solid #F2C4CC"></i>Demande en attente</span>'
              '<span><i style="border:1px dashed #DCD4C8"></i>Libre</span></div>')
    st.markdown(f'<div class="panel"><div class="panel-h"><div class="t3">Calendrier des chambres</div><span>7 prochains jours</span></div>'
                f'<div class="panel-b"><div class="cal">{head}{body}</div>{legend}</div></div>', unsafe_allow_html=True)


def host_dashboard(dars, bks):
    page_head("Bonjour Lalla Khadija", "Voici votre journée, préparée par Rafiq.")
    kpis([("msg", "red", "2", "demandes en attente", ""), ("wallet", "green", "2 340 DH", "revenus du mois", ""),
          ("star", "blue", "4,9 / 5", "note des voyageurs", "")])
    a, b = st.columns([1.45, 1], gap="medium")
    with a:
        todo = [("alert", "red", "2 demandes à accepter ou refuser", "Amira Benali (demain) et Sofia Rossi (samedi)", "Urgent"),
                ("msg", "gold", "Répondre à Amira avant ce soir", "Elle demande si elle peut arriver vers 15 h", "Aujourd’hui"),
                ("trend", "green", "Votre prix est juste pour Maârif", "420 DH la nuit · 430 à 480 DH conseillés les soirs de match", "Conseil")]
        rows = "".join(f'<div class="alert"><div class="ic {tone}">{icon(ic, 15)}</div><div><b>{t}</b><p>{d}</p></div><span class="when">{badge(w, tone)}</span></div>'
                       for ic, tone, t, d, w in todo)
        st.markdown(f'<div class="panel"><div class="panel-h"><div class="t3">À faire aujourd’hui</div><span>préparé par Rafiq</span></div>{rows}</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-h"><div class="t3">Qui veut venir chez vous</div><span>2 en attente</span></div>', unsafe_allow_html=True)
        for d in DEMANDS:
            request(d)
    with b:
        calendar_panel()
        st.markdown(
            '<div class="panel" style="margin-top:12px"><div class="panel-h"><div class="t3">Mes revenus</div><span>décembre</span></div>'
            '<div class="list-row"><div><b>Emma</b> <span class="muted">· Pays-Bas</span><br><span class="muted" style="font-size:12.5px">2 nuits + repas maison</span></div><b class="num">960 DH</b></div>'
            '<div class="list-row"><div><b>Nour</b> <span class="muted">· Égypte</span><br><span class="muted" style="font-size:12.5px">3 nuits + hammam</span></div><b class="num">1 380 DH</b></div>'
            '<div class="list-row" style="background:#FBFAF7"><b>Total versé</b><b class="num" style="color:#0F6B45">2 340 DH</b></div></div>', unsafe_allow_html=True)


def host_requests():
    page_head("Demandes de réservation", "Chaque message est traduit automatiquement en Darija.")
    for d in DEMANDS:
        request(d)
    blocked_request()


def host_house(dars):
    d = dars[dars.name == MY_DAR].iloc[0]
    page_head("Ma maison", "Dar Lalla Khadija · visible par les voyageuses en français, anglais et espagnol.")
    a, b = st.columns([1.4, 1], gap="medium")
    with a:
        with st.form("house"):
            st.text_input("Catégorie", value=d.category, disabled=True)
            price = st.number_input("Prix par nuit (DH)", value=int(d.price), min_value=100, max_value=2000, step=10)
            st.multiselect("Packs culturels proposés", ["Repas maison", "Visite souk", "Hammam", "Atelier cuisine"],
                           default=[x for x in json.loads(d.packs) if x in ["Repas maison", "Visite souk", "Hammam", "Atelier cuisine"]])
            st.text_area("Règles de la maison", value=d.rules)
            save = st.form_submit_button("Enregistrer et republier", use_container_width=True)
        if save:
            if price > 600:
                st.error("Prix supérieur au plafond des soirs de match (600 DH) : refusé par le garde-fou.")
            else:
                db.update_price(int(d.id), int(price)); st.success("Maison enregistrée et republiée en FR, EN et ES.")
    with b:
        st.markdown(f'<div class="panel book"><div class="book-img"><img src="{esc(DAR_IMAGES[MY_DAR])}" alt=""></div><div class="panel-b">'
                    f'<span class="muted" style="font-size:12px">Aperçu voyageur</span><div class="t3" style="margin-top:4px">{esc(d["name"])}</div>'
                    f'<div class="loc">{icon("pin", 13)}{esc(d.city)} · {esc(d.district)}</div>'
                    f'<div class="rows"><div class="row">{icon("scale", 15)}<span>Prix conseillé : 430 à 480 DH · plafond 600 DH</span></div>'
                    f'<div class="row">{icon("globe", 15)}<span>Annonce traduite en FR, EN et ES</span></div></div></div></div>', unsafe_allow_html=True)


def host_messages():
    page_head("Messages", "Vous écrivez en Darija, Lucía lit en espagnol.")
    st.markdown(f'<div class="panel"><div class="panel-h"><div class="t3">Lucía <span class="muted" style="font-weight:500">· Madrid</span></div>{badge("Traduction ES ⇄ Darija", "blue", "globe")}</div>'
                '<div class="panel-b"><div class="bubble agent" style="max-width:78%"><span class="who">Lucía · ES</span>Hola Khadija, llego a medianoche después del partido. ¡Gracias!'
                '<span class="fr" style="direction:rtl;text-align:right">سلام خديجة، غادي نوصل مع الطناش من بعد الماتش. شكراً</span></div><div style="clear:both"></div></div></div>',
                unsafe_allow_html=True)
    with st.form("message", clear_on_submit=True):
        text = st.text_input("Message à Lucía", placeholder="Écrivez en Darija… ex : merhba bik, ghadi nkhelli lik atay", label_visibility="collapsed")
        sent = st.form_submit_button("Envoyer et traduire", use_container_width=True)
    if sent and text:
        handle_message("Traduis en espagnol ce message : " + text, "hote", False, "host")
        st.success("Message envoyé et traduit pour Lucía.")


# --------------------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------------------
def app(space):
    sidebar(space)
    dars, bks = db.list_dars(), db.list_bookings()
    p = st.session_state.trav_page if space == "traveler" else st.session_state.host_page
    topbar(space, p)
    main, side = st.columns([2.6, 1], gap="large")
    with main:
        if space == "traveler":
            if p == "Mes réservations":
                page_head("Mes réservations", "Vos séjours et expériences culturelles.")
                bookings_list(bks, title=False)
            elif p == "Pourquoi DAR DIYAFA":
                why()
            else:
                houses(dars, bks)
        else:
            if p == "Demandes": host_requests()
            elif p == "Ma maison": host_house(dars)
            elif p == "Messages": host_messages()
            elif p == "Pourquoi nous": why()
            else: host_dashboard(dars, bks)
    with side:
        agent(space)


if st.session_state.space is None:
    welcome()
else:
    app(st.session_state.space)
