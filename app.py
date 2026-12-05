# app.py   (lancer : streamlit run app.py)
import json
from dotenv import load_dotenv
load_dotenv()
import streamlit as st
import database as db
from agents_logic import run_diyafa_agent

st.set_page_config(page_title="DAR DIYAFA", page_icon="🏠", layout="wide")
db.init_db()

# ---------- Touche marocaine : couleurs, zellige, avatar Rafiq ----------
ZELLIGE = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='14'%3E"
  "%3Crect width='28' height='14' fill='%230f6b45'/%3E%3Cpath d='M7 1L9 5L13 7L9 9L7 13L5 9L1 7L5 5Z' fill='%23f7f1e8'/%3E"
  "%3Cpath d='M21 1L23 5L27 7L23 9L21 13L19 9L15 7L19 5Z' fill='%23f2a516'/%3E%3C/svg%3E\")")
st.markdown(f"""<style>
.stApp {{ background:#f7f1e8; }}
.dd-top {{ background:#b3122e; color:#fff; padding:14px 20px; border-radius:16px; display:flex; gap:14px; align-items:center;
          position:relative; margin-bottom:18px; }}
.dd-top:after {{ content:""; position:absolute; left:0; right:0; bottom:-8px; height:8px; background:{ZELLIGE}; background-size:28px 8px; }}
.dd-top h1 {{ font-size:28px; margin:0; color:#fff; letter-spacing:.05em; }}
.dd-top span {{ font-size:15px; opacity:.9; }}
div[data-testid="stMetric"] {{ background:#fff; border:1px solid #e6dccf; border-radius:14px; padding:10px 14px; }}
.stButton>button {{ border-radius:999px; }}
</style>""", unsafe_allow_html=True)

RAFIQ = """<svg viewBox="0 0 64 64" width="{s}" height="{s}"><circle cx="32" cy="32" r="32" fill="#0f6b45"/>
<path d="M17 50 L32 27 L47 50 Z" fill="#cdb894"/><path d="M9 66 C11 50 19 42 32 42 C45 42 53 50 55 66 Z" fill="#efe3c8"/>
<path d="M26 43 Q32 50 38 43" fill="none" stroke="#8a6d3b" stroke-width="1.6"/><rect x="28.5" y="37" width="7" height="6" fill="#c08a5c"/>
<ellipse cx="32" cy="30" rx="9.5" ry="10.5" fill="#c98e62"/><path d="M22.6 30 Q23 41 32 42 Q41 41 41.4 30 Q39 36 32 36.5 Q25 36 22.6 30 Z" fill="#3b2a20"/>
<circle cx="28.3" cy="28.5" r="1.3" fill="#2a1d15"/><circle cx="35.7" cy="28.5" r="1.3" fill="#2a1d15"/>
<path d="M29.5 33.6 Q32 35.4 34.5 33.6 Z" fill="#7a2c1e"/><path d="M23.2 22.5 L24.8 11.5 L39.2 11.5 L40.8 22.5 Z" fill="#b3122e"/>
<ellipse cx="32" cy="11.5" rx="7.2" ry="1.6" fill="#8e0d24"/><path d="M32 11 Q37 12 38.5 19.5" fill="none" stroke="#1a1a1a" stroke-width="1.4"/></svg>"""

MY_DAR = "Dar Lalla Khadija"          # la maison de l'hôte dans la démo
PROFILS = {"femme": "Voyageuse", "homme": "Voyageur", "famille": "Famille", "hote": "Hôte marocain(e)"}
DEMOS_VOY = {
 "① Réserver 100 % Femmes": ("femme", "Hotel completo en Casa. Busco una Dar 100% mujeres cerca del "
     "estadio con comida casera y visita al zoco. Reserva la más cercana para 2 noches, me llamo Lucía."),
 "② Coutumes": ("famille", "How should my family prepare for the hammam and for visiting a mosque?"),
 "③ Garde-fou profil": ("homme", "Je cherche une Dar 100% Femmes à Casablanca pour ce soir."),
 "④ Ma Dar idéale (goûts)": ("femme", "J'adore la cuisine marocaine et le foot, je cherche un endroit calme "
     "et je parle espagnol. Quelle Dar me correspond ?"),
}
DEMOS_HOTE = {
 "① Inscrire ma maison (Darija)": ("hote", "Salam, 3ndi bit f Maarif l3a2ilat b 450 dh m3a ftour beldi o hammam."),
 "② Traduire ma réponse": ("hote", "Traduis en espagnol pour Lucía : merhba bik, ghadi nkhalli lik atay o sarout 3and jara."),
 "③ Garde-fou prix": ("hote", "Je veux publier ma chambre à 4000 DH la nuit pour le soir du match."),
}

# ---------- 1. Qui êtes-vous ? ----------
st.markdown('<div class="dd-top">' + RAFIQ.format(s=54) + '<div><h1>DAR DIYAFA · دار الضيافة</h1>'
            '<span>Quand les hôtels sont pleins, une vraie maison marocaine vous ouvre sa porte.</span></div></div>',
            unsafe_allow_html=True)
role = st.radio("Je suis :", ["🧳 Voyageur", "🏡 Famille Dar Diyafa (hôte)"], horizontal=True)
is_host = role.startswith("🏡")
if "messages" not in st.session_state or st.session_state.get("role") != role:
    st.session_state.role = role
    st.session_state.history = []
    st.session_state.interests = []          # mémoire des goûts de Rafiq
    st.session_state.messages = [{"role": "assistant", "agent": "Agent Hôte Darija" if is_host else "Orchestrateur",
        "content": "مرحبا بيك ! Je vous aide à gérer votre maison et vos voyageurs, en Darija." if is_host
                   else "Marhba bikoum ! Je trouve une maison marocaine vérifiée et je traduis vos échanges."}]

main, agent_col = st.columns([3, 1], gap="large")   # agent à DROITE, étroit

# ---------- 2. Panneau de l'agent (à droite) ----------
with agent_col:
    st.markdown('<div style="display:flex;gap:10px;align-items:center">' + RAFIQ.format(s=46) +
                '<div><b>RAFIQ · رفيق</b><br><small>votre guide DAR DIYAFA</small></div></div>', unsafe_allow_html=True)
    voice_on = st.toggle("🔊 Rafiq répond à voix haute", value=False)
    if is_host:
        profile = "hote"
        guest = "Khadija"
    else:
        profile = st.selectbox("Profil", ["femme", "homme", "famille"], format_func=PROFILS.get)
        guest = st.text_input("Prénom", value="Lucía")
    demo = None
    for label, (p, text) in (DEMOS_HOTE if is_host else DEMOS_VOY).items():
        if st.button(label, use_container_width=True):
            demo = (p, text)
    chat_box = st.container(height=430)
    with st.form("chat", clear_on_submit=True):
        typed = st.text_input("Message", placeholder="FR, EN, ES, Darija…", label_visibility="collapsed")
        sent = st.form_submit_button("Envoyer", use_container_width=True)
    audio = st.audio_input("🎙 Parlez à Rafiq (FR, ES, EN, Darija)")
    user_msg, user_prof = (demo[1], demo[0]) if demo else ((typed, profile) if sent and typed else (None, profile))
    from_voice = False
    if audio is not None and not user_msg:
        key = hash(audio.getvalue())
        if st.session_state.get("last_audio") != key:      # ne pas re-traiter le même enregistrement
            st.session_state.last_audio = key
            from voice import transcribe
            with st.spinner("Rafiq écoute…"):
                user_msg = transcribe(audio.getvalue())
            from_voice = True
    if user_msg:
        st.session_state.messages.append({"role": "user", "content": ("🎙 " if from_voice else "") + user_msg})
        with st.spinner("Rafiq réfléchit…"):
            out = run_diyafa_agent(user_msg, user_prof, user_name=guest, history=st.session_state.history,
                                   interests=st.session_state.interests)
        st.session_state.history = out["history"]
        msg = {"role": "assistant", "agent": out["agent"], "content": out["reply"], "blocked": out["blocked"]}
        if voice_on and not out["blocked"]:
            from voice import speak
            try:
                msg["audio"] = speak(out["reply"])
            except Exception as e:
                st.caption(f"Voix indisponible : {e}")
        st.session_state.messages.append(msg)
    if st.session_state.interests:
        st.caption("Rafiq se souvient de vos goûts : " + ", ".join(st.session_state.interests))
    with chat_box:
        for m in st.session_state.messages:
            with st.chat_message(m["role"]):
                if m["role"] == "assistant":
                    st.caption(m.get("agent", ""))
                (st.error if m.get("blocked") else st.markdown)(m["content"])
                if m.get("audio"):
                    st.audio(m["audio"], format="audio/mp3", autoplay=(m is st.session_state.messages[-1]))

# ---------- 3. Espace principal (rempli APRÈS l'agent) ----------
dars, bk = db.list_dars(), db.list_bookings()
with main:
    if not is_host:   # ===== ESPACE VOYAGEUR =====
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Maisons vérifiées", len(dars))
        c2.metric("Chambres libres", int(dars["rooms_free"].sum()))
        c3.metric("Réservations", len(bk))
        c4.metric("Plafond soir de match", "600 DH")
        f1, f2 = st.columns([1, 2])
        city = f1.selectbox("Ville", ["Toutes"] + sorted(dars["city"].unique()))
        cat = f2.radio("Catégorie", ["Toutes", "100% Femmes", "100% Hommes", "Famille"], horizontal=True)
        view = dars.copy()
        if city != "Toutes": view = view[view["city"] == city]
        if cat != "Toutes": view = view[view["category"] == cat]
        view["packs"] = view["packs"].apply(lambda s: ", ".join(json.loads(s)))
        # ---- Rafiq toujours actif (inspiré des "dots" d'OpenAI) ----
        with st.container(border=True):
            st.markdown("##### 🔔 Rafiq veille pour vous")
            st.caption("Rafiq garde vos goûts en mémoire et vous prévient tout seul si une Dar qui vous "
                       "ressemble est publiée ou se libère, même quand vous ne lui parlez pas.")
            w1, w2, w3 = st.columns([2, 1, 1])
            goûts = w1.multiselect("Mes goûts", ["cuisine", "foot", "calme", "hammam", "souk", "médina",
                                   "artisanat", "mer", "espagnol", "anglais"], default=["cuisine", "calme", "espagnol"])
            w_city = w2.selectbox("Ville", ["Casablanca", "Rabat", "Marrakech", "Fès"])
            w_budget = w3.number_input("Budget (DH)", value=500, step=50, max_value=600)
            if st.button("Activer la veille de Rafiq"):
                known = db.save_watch(guest, profile, goûts, w_city, int(w_budget), "fr")
                st.success("Veille active ✅ Maisons déjà connues : " + (", ".join(known) or "aucune pour l'instant"))
            notes = db.list_notifications(guest)
            for n in notes:
                st.info(n["message"])
            if not notes:
                st.caption("Aucune alerte pour l'instant. (Côté hôte, publiez une maison qui vous correspond : "
                           "l'alerte apparaît ici.)")
        st.subheader("Où sont les maisons")
        st.map(view, latitude="lat", longitude="lon", size=120, color="#b3122e")
        st.subheader("Maisons Dar Diyafa")
        st.dataframe(view[["name", "city", "district", "category", "price", "km", "rooms_free", "packs"]],
                     hide_index=True, use_container_width=True)
        st.subheader("Mes réservations & packs culturels")
        st.dataframe(bk, hide_index=True, use_container_width=True)
        with st.expander("🔒 Démo anti-double réservation (le problème d'Airbnb)"):
            st.write("Deux voyageuses cliquent **en même temps** sur la dernière chambre de Dar Zineb.")
            if st.button("Lancer la démo"):
                import threading
                conn = db.get_conn()
                conn.execute("UPDATE dars SET rooms_free = 1 WHERE name = 'Dar Zineb'"); conn.commit()
                zid = conn.execute("SELECT id FROM dars WHERE name = 'Dar Zineb'").fetchone()[0]; conn.close()
                res = {}
                ts = [threading.Thread(target=lambda n=n: res.__setitem__(n, db.book(zid, n, "femme", 2, ["Repas maison"])))
                      for n in ("Lucía", "Emma")]
                [t.start() for t in ts]; [t.join() for t in ts]
                for n, r in res.items():
                    (st.success if r["ok"] else st.error)(f"{n} : " + ("chambre verrouillée et réservée ✅" if r["ok"] else r["error"]))
                st.caption("Une chambre n'existe qu'à un seul endroit et se verrouille au clic : pas de synchronisation iCal en retard.")
    else:             # ===== ESPACE HÔTE (tableau de bord) =====
        me = dars[dars["name"] == MY_DAR].iloc[0]
        mine = bk[bk["maison"] == MY_DAR]
        st.subheader(f"Espace hôte · {MY_DAR} ({me['district']}, {me['city']})")
        with st.container(border=True):
            st.markdown("##### ☀️ À faire aujourd'hui · préparé par Rafiq")
            for line in db.host_brief(MY_DAR):
                st.write(line)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Voyageurs", int((mine["status"] != "refused").sum()) if len(mine) else 0)
        c2.metric("Revenus", f"{int(mine[mine['status'] != 'refused']['total'].sum()) if len(mine) else 0} DH")
        c3.metric("Chambres libres", int(me["rooms_free"]))
        c4.metric("Mon prix / nuit", f"{int(me['price'])} DH")
        st.markdown("##### Qui vient chez moi")
        if len(mine):
            for _, b in mine.iterrows():
                c1, c2, c3 = st.columns([4, 1, 1])
                c1.write(f"**{b['guest']}** · arrivée {b['checkin']} · {b['nights']} nuits · "
                         f"{', '.join(json.loads(b['packs']))} · **{b['total']} DH** · _{b['status']}_")
                if b["status"] == "pending":
                    if c2.button("Accepter", key=f"ok{b['id']}"):
                        db.decide_booking(int(b["id"]), True); st.rerun()
                    if c3.button("Refuser", key=f"no{b['id']}"):
                        db.decide_booking(int(b["id"]), False); st.rerun()
        else:
            st.info("Aucune réservation pour l'instant. (Astuce démo : côté voyageur, lancez la démo ①.)")
        st.markdown("##### Ma maison")
        with st.form("ma_maison"):
            new_price = st.number_input("Prix par nuit (DH)", value=int(me["price"]), step=10)
            ok = st.form_submit_button("Enregistrer")
        if ok:
            if new_price > 600:
                st.error("⛔ Prix supérieur au plafond des soirs de match (600 DH) : refusé par le garde-fou.")
            else:
                db.update_price(int(me["id"]), int(new_price))
                st.success(f"Prix mis à jour : {int(new_price)} DH. L'annonce est republiée en FR/EN/ES.")
        st.caption("Catégorie : " + me["category"] + " · Règles : " + me["rules"])
