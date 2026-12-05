"""DAR DIYAFA — interface voyageur et hôte."""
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
st.set_page_config(page_title="DAR DIYAFA", page_icon="🏠", layout="wide")
db.init_db()

ZELLIGE = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='14'%3E%3Crect width='28' height='14' fill='%230f6b45'/%3E%3Cpath d='M7 1L9 5L13 7L9 9L7 13L5 9L1 7L5 5Z' fill='%23f7f1e8'/%3E%3Cpath d='M21 1L23 5L27 7L23 9L21 13L19 9L15 7L19 5Z' fill='%23f2a516'/%3E%3C/svg%3E\")"
RAFIQ = """<svg viewBox="0 0 64 64" width="{s}" height="{s}">
<circle cx="32" cy="32" r="31" fill="#0f6b45" stroke="#f2a516" stroke-width="2"/><path d="M17 52 L32 29 L47 52 Z" fill="#cdb894"/><path d="M9 66 C11 50 19 42 32 42 C45 42 53 50 55 66 Z" fill="#efe3c8"/><ellipse cx="32" cy="30" rx="9.5" ry="10.5" fill="#c98e62"/><path d="M22.6 30 Q23 41 32 42 Q41 41 41.4 30 Q39 36 32 36.5 Q25 36 22.6 30 Z" fill="#3b2a20"/><circle cx="28" cy="29" r="1.2"/><circle cx="36" cy="29" r="1.2"/><path d="M23 22 L25 11 L39 11 L41 22 Z" fill="#b3122e"/><ellipse cx="32" cy="11.5" rx="7.2" ry="1.6" fill="#8e0d24"/></svg>"""
MY_DAR = "Dar Lalla Khadija"
PROFILES = {"femme": "Voyageuse", "homme": "Voyageur", "famille": "Famille", "hote": "Hôte marocain(e)"}
DEMANDS = [
    {"id":"amira","i":"A","c":"#7654e8","name":"Amira Benali","country":"FR","meta":"Voyageuse seule · France · Demain · 3 nuits · Match de groupe · Rabat (train)","packs":"Hammam","total":"1 380 DH","msg":"Bonjour, est-ce que je peux arriver vers 15 h ?","ar":"السلام، واش نقدر نوصل مع الثلاثة؟"},
    {"id":"sofia","i":"S","c":"#087f53","name":"Sofia Rossi","country":"IT","meta":"Voyageuse seule · Italie · Samedi · 2 nuits · Huitième de finale","packs":"Repas maison · Hammam","total":"1 080 DH","msg":"Ciao! I would love to learn how to cook tajine with you.","ar":"السلام! بغيت نتعلم نطيب الطاجين معاك."},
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
DEMOS_VOY = {
    "Trouver ma Dar": "Hotel completo en Casa. Busco una Dar 100% mujeres cerca del estadio para 2 noches.",
    "Coutumes": "How should my family prepare for the hammam and for visiting a mosque?",
}
DEMOS_HOTE = {
    "Inscrire ma maison": "Salam, 3ndi bit f Maarif l3a2ilat b 450 dh m3a ftour beldi o hammam.",
    "Traduire une réponse": "Traduis en espagnol : merhba bik, ghadi nkhalli lik atay o sarout 3and jara.",
}
SHOW_FR_UNDER_DARIJA = True

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Outfit:wght@600;700;800&display=swap');
:root{{--red:#c81035;--cream:#f8f0df;--ink:#130f0d;--panel:#211b17;--line:#41372f;--gold:#f0ad1e;--green:#35ca8e;--muted:#b7a795}}*{{font-family:'DM Sans',sans-serif}}.stApp{{background-color:var(--ink);background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='64' height='64'%3E%3Cpath d='M32 8l8 8-8 8-8-8zM32 24l8 8-8 8-8-8zM16 24l8 8-8 8-8-8zM48 24l8 8-8 8-8-8z' fill='none' stroke='%23532a2a' stroke-opacity='.32'/%3E%3C/svg%3E");color:var(--cream)}}#MainMenu,footer,header{{visibility:hidden}}.block-container{{max-width:none;padding:0 18px 28px}}h1,h2,h3{{font-family:Outfit,sans-serif;color:var(--cream)!important}}h2{{font-size:1.3rem!important}}p,label,li{{color:var(--cream)}}.dd-header{{margin:0 -18px 15px;padding:7px 18px 14px;background:var(--red);border-bottom:7px solid transparent;border-image:{ZELLIGE} 8 round}}.brand{{display:flex;align-items:center;gap:9px;color:#fff;font-family:Outfit;font-size:22px;font-weight:800}}.brand small{{font-size:19px}}.panel,.stat,.card,.request{{background:rgba(33,27,23,.97);border:1px solid var(--line);border-radius:17px}}.stat{{padding:13px;min-height:70px}}.stat b{{display:block;font-family:Outfit;font-size:27px;color:#fff}}.stat span,.muted{{color:var(--muted);font-size:13px}}.section{{display:flex;justify-content:space-between;align-items:center;margin:15px 0 8px}}.pill,.tag{{display:inline-block;border-radius:999px;padding:3px 8px;font-size:12px;font-weight:700}}.pill{{background:#154b3b;color:#4ce2a2}}.tag{{background:#34302c;color:#e3d4c4;margin:3px 3px 0 0}}.stButton>button,.stFormSubmitButton>button{{background:var(--red);border-color:var(--red);color:#fff;border-radius:10px;font-weight:700}}.stButton>button:hover,.stFormSubmitButton>button:hover{{background:#e13b5a;border-color:#e13b5a;color:#fff}}.nav .stButton>button{{background:transparent;border:0;border-radius:9px;white-space:nowrap}}.nav.active .stButton>button{{background:#dc3c59!important}}.switch .stButton>button{{background:transparent;border:1px solid #f9b7c0;border-radius:999px}}.welcome{{max-width:980px;margin:37px auto}}.hero{{display:flex;gap:25px;align-items:center;padding:22px;border-top:5px solid #0f6b45}}.hero h1{{font-size:38px!important;line-height:1.1;margin:0}}.avatar-hero{{height:140px;min-width:140px;display:grid;place-items:center;background:#1c4d6a;border:4px solid var(--gold)}}.role{{min-height:345px;padding:16px;border:1px solid var(--line);border-radius:22px;background:var(--panel)}}.role:first-child{{border-color:#dd3153}}.role-img{{height:135px;margin:-16px -16px 16px;border-radius:48% 52% 0 0;border-bottom:7px solid #0f6b45;background:linear-gradient(160deg,#f4d093,#c93b4e)}}.host .role-img{{background:linear-gradient(160deg,#b6e2cf,#087a59)}}.card{{overflow:hidden;min-height:220px}}.photo{{height:76px;background:linear-gradient(160deg,#f3cb8e,#c5344d);border-bottom:7px solid #0f6b45}}.card:nth-child(3n+2) .photo{{background:linear-gradient(160deg,#eba35e,#905a42)}}.card:nth-child(3n) .photo{{background:linear-gradient(160deg,#a8d5bf,#398169)}}.cardbody{{padding:10px 12px}}.cardbody h3{{margin:3px 0!important}}.price{{font-size:17px;font-weight:800}}.filter{{padding:8px 12px;margin:10px 0}}.detail{{padding:14px;min-height:465px}}.detail ul{{padding-left:18px;color:#c5b5a3}}.pack{{display:flex;justify-content:space-between;padding:9px;border:1px solid #463c34;border-radius:9px;margin:6px 0}}.request{{padding:14px;margin:9px 0}}.request-head{{display:flex;gap:12px}}.av{{display:grid;place-items:center;width:43px;height:43px;border-radius:50%;font-weight:800;color:#fff;flex:none}}.request h3{{margin:0!important}}.request p{{margin:3px 0;color:#c3b19d;font-size:13px}}.quote{{border-left:3px solid var(--gold);padding-left:9px;color:#fff!important;margin-top:8px!important}}.blocked{{border-color:#9b1730;background:#30171b}}.agent{{position:sticky;top:12px;background:#1b1612;border-left:1px solid #4b3f36;min-height:calc(100vh - 35px);padding:12px;margin:-2px -18px 0 0}}.agent-head{{display:flex;align-items:center;gap:9px;padding-bottom:12px;border-bottom:1px solid #40362f}}.agent-head small{{color:#cab692;display:block}}.badge{{margin-left:auto;background:#073c2b;color:#48d796;border-radius:20px;padding:5px 9px;font-size:11px}}.agent-action .stButton>button{{background:transparent;border:1px solid #41372f;border-radius:999px;font-size:12px;text-align:left;padding:.38rem .5rem}}.reply{{border:1px solid #41372f;border-radius:13px;padding:11px;margin:11px 0;background:#25201c}}.reply p{{font-size:13px;margin:6px 0}}[data-testid=stChatMessage]{{background:#27211c;border:1px solid #41372f;border-radius:12px;padding:8px;margin-bottom:6px}}[data-testid=stVerticalBlockBorderWrapper]{{background:#16120f;border-color:#4b3e35}}.table{{width:100%;border-collapse:collapse;font-size:13px}}.table td,.table th{{border-bottom:1px solid #463a31;padding:9px;text-align:left}}.table td:last-child,.table th:last-child{{background:#123123;color:#45d895}}.cities{{display:flex;gap:9px;margin:10px 0;overflow:auto}}.city{{min-width:150px;padding:9px;border:1px solid var(--line);border-radius:12px;font-size:12px}}.city b{{display:block;font-size:15px}}.todo{{border-left:5px solid var(--gold);padding:14px}}@media(max-width:900px){{.agent{{position:relative;margin:10px 0;min-height:auto;border:1px solid #4b3f36;border-radius:15px}}.avatar-hero{{display:none}}.hero h1{{font-size:28px!important}}}}
</style>""", unsafe_allow_html=True)
st.markdown(f"""<style>
.role .role-img {{
  background: url("{DAR_IMAGES['Dar Lalla Khadija']}") center 52% / cover no-repeat !important;
}}
.role.host .role-img {{
  background: url("{DAR_IMAGES['Riad Yasmine']}") center 48% / cover no-repeat !important;
}}
</style>""", unsafe_allow_html=True)
st.markdown("""<style>
.agent { position:static!important; min-height:0!important; margin:0 0 8px!important; padding:12px!important; background:#1b1612!important; border:1px solid #4b3f36!important; border-radius:15px!important; }
.rafiq-chat [data-testid="stVerticalBlockBorderWrapper"] { background:#16120f; border-color:#4b3e35; }
.rafiq-bubble { clear:both; width:fit-content; max-width:88%; margin:7px 0; padding:10px 12px; border-radius:14px; background:#2a231e; border:1px solid #473b33; color:#fff; }
.rafiq-bubble.user { float:right; background:#5a1630; border-color:#8b2447; text-align:right; }
.rafiq-bubble.agent { float:left; }
.rafiq-bubble .agent-name { display:block; color:#cbb99f; font-size:11px; margin-bottom:4px; }
.rafiq-bubble .fr-note { display:block; color:#b7a795; font-size:11px; margin-top:7px; }
div[data-testid="stTextInput"] input { min-height:58px; border-radius:20px!important; border:1px solid #c8102e!important; font-size:15px!important; padding:0 20px!important; }
div[data-testid="stAudioInput"] { min-height:58px; position:relative; }
div[data-testid="stAudioInput"] button { min-height:58px!important; min-width:58px!important; border-radius:15px!important; border-color:#c8102e!important; }
div[data-testid="stAudioInput"]::after { content:"🎙"; position:absolute; inset:0; display:grid; place-items:center; color:#c81035; font-size:25px; pointer-events:none; z-index:5; }
.st-key-send_traveler button, .st-key-send_host button { width:58px!important; min-width:58px!important; height:58px!important; min-height:58px!important; padding:0!important; border-radius:50%!important; font-size:24px!important; line-height:1!important; background:#c81035!important; color:#fff!important; border-color:#c81035!important; }
.photo { position:relative; }
.photo .dar-image { display:block; width:100%; height:100%; object-fit:cover; }
</style>""", unsafe_allow_html=True)

for key, val in {"space":None,"trav_page":"Maisons","host_page":"Tableau de bord","selected_dar":None,"chats":{"voy":[],"hote":[]},"histories":{"voy":[],"hote":[]},"interests":[],"decisions":{},"audio_nonce":{"voy":0,"hote":0},"pending_text":{},"pending_audio":{}}.items():
    st.session_state.setdefault(key, val)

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

def top(space):
    nav = ["Maisons","Mes réservations","Pourquoi DAR DIYAFA"] if space == "traveler" else ["Tableau de bord","Demandes","Ma maison","Messages","Pourquoi nous"]
    current = st.session_state.trav_page if space == "traveler" else st.session_state.host_page
    st.markdown('<div class="dd-header"><div class="brand">'+RAFIQ.format(s=40)+'<span>DAR DIYAFA</span><small>دار الضيافة</small></div></div>', unsafe_allow_html=True)
    cols = st.columns([1]*len(nav)+[1.3,.65])
    for n, name in enumerate(nav):
        with cols[n]:
            st.markdown('<div class="nav '+("active" if current==name else "")+'">',unsafe_allow_html=True)
            if st.button(name,key="nav_"+space+name,use_container_width=True): page(space,name)
            st.markdown("</div>",unsafe_allow_html=True)
    with cols[-2]:
        st.markdown('<div class="switch">',unsafe_allow_html=True)
        if st.button("Espace hôte · Khadija ⇄" if space=="host" else "Espace voyageur · Lucía ⇄",key="switch",use_container_width=True):
            st.session_state.space = "traveler" if space=="host" else "host"; st.rerun()
        st.markdown("</div>",unsafe_allow_html=True)
    with cols[-1]: st.button("Agent ›",key="agent",use_container_width=True)

def welcome():
    st.markdown('<div class="dd-header"><div class="brand">'+RAFIQ.format(s=40)+'<span>DAR DIYAFA</span><small>دار الضيافة</small></div></div>',unsafe_allow_html=True)
    st.markdown('<div class="welcome"><div class="panel hero"><div class="avatar-hero">'+RAFIQ.format(s=108)+'</div><div><h1>Bienvenue chez DAR DIYAFA<br>مرحبا بكم</h1><p><b>Salam, ana Rafiq !</b> Je suis le guide de DAR DIYAFA. Quand les hôtels sont pleins le soir du match, je vous trouve une vraie maison marocaine qui vous ressemble, au prix juste.</p></div></div><p class="muted" style="text-align:center;margin:20px">Vous venez pour un match et cherchez une maison marocaine ? Ou vous êtes une famille qui ouvre sa porte ? Choisissez votre espace.</p></div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        st.markdown('<div class="role"><div class="role-img"></div><h2>Je suis voyageur</h2><p class="muted">Supporter, touriste, famille en voyage</p><ul><li>Trouver une Dar vérifiée près du stade</li><li>Réserver des expériences culturelles</li><li>Parler à la famille dans ma langue, SOS 24h/24</li></ul></div>',unsafe_allow_html=True)
        if st.button("Entrer dans l’espace voyageur →",key="go_traveler",use_container_width=True): st.session_state.space="traveler";st.rerun()
    with b:
        st.markdown('<div class="role host"><div class="role-img"></div><h2>Je suis une famille Dar Diyafa</h2><p class="muted">J’accueille des voyageurs chez moi</p><ul><li>Voir qui veut venir chez moi, accepter ou refuser</li><li>Suivre mes revenus et mon calendrier</li><li>Gérer ma maison en Darija avec l’aide de l’agent</li></ul></div>',unsafe_allow_html=True)
        if st.button("Entrer dans l’espace hôte →",key="go_host",use_container_width=True): st.session_state.space="host";st.rerun()

def agent(space):
    host = space == "host"
    chat_key = "hote" if host else "voy"
    profile = "hote" if host else st.session_state.get("profile", "femme")
    st.markdown('<div class="agent"><div class="agent-head">'+RAFIQ.format(s=50)+'<div><b>RAFIQ · رفيق</b><small>votre guide</small></div></div>', unsafe_allow_html=True)
    a,b=st.columns(2)
    with a: st.selectbox("Langue",["Darija","Français","Español"] if host else ["Español","Français","English","Darija"],label_visibility="collapsed",key="language"+space)
    with b:
        if host: st.selectbox("Profil",["hote"],format_func=PROFILES.get,label_visibility="collapsed")
        else: profile=st.selectbox("Profil",["femme","homme","famille"],format_func=PROFILES.get,label_visibility="collapsed",key="profile")
    voice_on = st.toggle("🔊 Rafiq répond à voix haute", key="voice_"+space)
    demo_mode = str(st.query_params.get("demo", "0")) == "1"
    if demo_mode:
        demos = DEMOS_HOTE if host else DEMOS_VOY
        with st.expander("Démos jury"):
            for label, prompt in demos.items():
                if st.button(label, key="demo_"+space+label):
                    handle_message(prompt, profile, False, space, voice_on)
                    st.rerun()
    chat_box = st.container(height=490, border=True)
    with chat_box:
        st.markdown('<div class="rafiq-chat">', unsafe_allow_html=True)
        for message in st.session_state.chats[chat_key]:
            role_class = "user" if message["role"] == "user" else "agent"
            content = html.escape(message["content"]).replace("\n", "<br>")
            agent_name = "" if message["role"] == "user" else '<span class="agent-name">'+html.escape(message.get("agent", "Rafiq"))+'</span>'
            note = '<span class="fr-note">'+html.escape(message["fr_note"])+'</span>' if message.get("fr_note") else ""
            st.markdown('<div class="rafiq-bubble '+role_class+'">'+agent_name+content+note+'</div><div style="clear:both"></div>', unsafe_allow_html=True)
            if message.get("audio"):
                st.audio(message["audio"], format="audio/mp3", autoplay=message is st.session_state.chats[chat_key][-1])
            if message.get("voice_error"):
                st.caption("Voix indisponible : " + message["voice_error"])
        st.markdown('<div id="rafiq-chat-end"></div></div>', unsafe_allow_html=True)
        components.html("""<script>
const end = window.parent.document.getElementById("rafiq-chat-end");
if (end) { let parent = end.parentElement; while (parent && parent.scrollHeight <= parent.clientHeight) parent = parent.parentElement; if (parent) parent.scrollTop = parent.scrollHeight; }
</script>""", height=0)
    st.markdown('<div class="rafiq-composer">', unsafe_allow_html=True)
    text_col, mic_col, send_col = st.columns([5.2, 1.15, .8], vertical_alignment="center")
    with text_col:
        st.text_input("Message à Rafiq", placeholder="✍️  Écrivez à Rafiq…", label_visibility="collapsed",
                      key="composer_"+space, on_change=queue_text, args=(space,))
    with mic_col:
        audio_key = "audio_"+space+"_"+str(st.session_state.audio_nonce[chat_key])
        st.audio_input("Micro", label_visibility="collapsed", key=audio_key, on_change=queue_audio, args=(space,))
    with send_col:
        if st.button("➤", key="send_"+space, help="Envoyer le message"):
            queue_text(space)
    st.markdown("</div>", unsafe_allow_html=True)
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
    st.markdown("</div>",unsafe_allow_html=True)

def stats(dars,bks):
    values=[("10","maisons vérifiées"),(str(int(dars.rooms_free.sum())),"chambres libres ce soir"),(str(len(bks)),"réservations confirmées"),("600 DH","prix plafond les soirs de match")]
    for col,(v,l) in zip(st.columns(4),values): col.markdown(f'<div class="stat"><b>{v}</b><span>{l}</span></div>',unsafe_allow_html=True)

def dar_card(dar):
    packs=json.loads(dar.packs)
    image = html.escape(DAR_IMAGES.get(dar["name"], ""), quote=True)
    st.markdown('<div class="card"><div class="photo"><img class="dar-image" src="'+image+'" alt="Photo de '+html.escape(dar["name"], quote=True)+'"><span class="tag" style="position:absolute;top:6px;left:6px;background:#4a5153">'+html.escape(dar.category)+'</span></div><div class="cardbody"><h3>'+html.escape(dar["name"])+'</h3><p class="muted">'+html.escape(dar.city)+' · '+html.escape(dar.district)+'</p>'+''.join('<span class="pill">'+html.escape(x)+'</span>' for x in packs[:2])+'<p class="price">'+str(dar.price)+' DH <small class="muted">/ nuit</small><span style="float:right;color:#49d99a;font-size:12px">'+str(dar.rooms_free)+' libres</span></p></div></div>',unsafe_allow_html=True)
    if st.button("Voir cette Dar",key="dar"+str(dar.id),use_container_width=True): st.session_state.selected_dar=int(dar.id);st.rerun()

def detail(dars):
    did=st.session_state.selected_dar or int(dars.iloc[0].id); d=dars[dars.id==did].iloc[0]; packs=json.loads(d.packs)
    selected=st.multiselect("Packs culturels (+120 DH)",packs,default=packs[:1],key="packs"+str(d.id)); total=int(d.price)*2+120*len(selected)
    image = html.escape(DAR_IMAGES.get(d["name"], ""), quote=True)
    st.markdown('<div class="card detail"><div class="photo"><img class="dar-image" src="'+image+'" alt="Photo de '+html.escape(d["name"], quote=True)+'"></div><h2>'+html.escape(d["name"])+'</h2><p class="muted">'+html.escape(d.city)+' · '+html.escape(d.district)+' · '+html.escape(d.host)+'</p><span class="pill">'+html.escape(d.category)+'</span> <span class="pill">✓ Identité vérifiée</span><ul><li>Langues : '+html.escape(d.languages)+'</li><li>Règles : '+html.escape(d.rules)+'</li><li>SOS 24h/24 · paiement versé après le séjour</li></ul><h3>Packs culturels (+120 DH)</h3>'+''.join('<div class="pack"><span>'+html.escape(p)+'</span><span>'+("✓" if p in selected else "")+'</span></div>' for p in packs)+'<p class="price" style="text-align:right">2 nuits + packs · '+str(total)+' DH</p></div>',unsafe_allow_html=True)
    if st.button("Réserver avec l’agent",key="book"+str(d.id),use_container_width=True):
        r=db.book(int(d.id),"Lucía","femme",2,selected,checkin="2026-06-12")
        if r["ok"]: st.success("Réservation créée chez "+r["dar"]+" · "+str(r["total"])+" DH");handle_message("Je viens de réserver "+d["name"]+" pour 2 nuits.","femme",False,"traveler")
        else: st.error(r["error"])

def houses(dars,bks):
    stats(dars,bks)
    st.markdown('<div class="cities"><div class="city" style="border-color:#9f1b38">Match de groupe · ce soir 21 h<b>Casablanca <span style="color:#dd3153">hôtels 95 %</span></b></div><div class="city">Match de groupe · demain 18 h<b>Rabat <span style="color:#e9ac28">hôtels 72 %</span></b></div><div class="city">Huitième de finale · samedi<b>Marrakech <span style="color:#e9ac28">hôtels 66 %</span></b></div><div class="city">Match de groupe · dimanche<b>Fès <span style="color:#49d99a">hôtels 51 %</span></b></div></div>',unsafe_allow_html=True)
    st.markdown('<div class="panel filter">',unsafe_allow_html=True);a,b,c=st.columns([1,1.5,1.2])
    with a: city=st.selectbox("Ville",["Toutes"]+sorted(dars.city.unique()),label_visibility="collapsed")
    with b: cat=st.radio("Catégorie",["Toutes","100% Femmes","100% Hommes","Famille"],horizontal=True,label_visibility="collapsed")
    with c: exp=st.selectbox("Expérience",["Toutes les expériences","Repas maison","Visite souk","Hammam"],label_visibility="collapsed")
    st.markdown("</div>",unsafe_allow_html=True)
    view=dars.copy()
    if city!="Toutes": view=view[view.city==city]
    if cat!="Toutes": view=view[view.category==cat]
    if exp!="Toutes les expériences": view=view[view.packs.apply(lambda x: exp in json.loads(x))]
    left,right=st.columns([2.15,1])
    with left:
        st.markdown('<div class="section"><h2>Maisons Dar Diyafa</h2><p class="muted">'+str(len(view))+' maisons</p></div>',unsafe_allow_html=True)
        cs=st.columns(3)
        for n,(_,d) in enumerate(view.iterrows()):
            with cs[n%3]: dar_card(d)
    with right: detail(dars)
    st.markdown('<div class="section"><h2>Réservations & packs culturels</h2><p class="muted">paiement versé à l’hôte après le séjour</p></div>',unsafe_allow_html=True)
    if bks.empty: st.markdown('<div class="panel" style="padding:20px;text-align:center;color:#cdbba3">Aucune réservation pour l’instant. Choisissez une Dar puis réservez avec Rafiq.</div>',unsafe_allow_html=True)
    else:
        for _,b in bks.iterrows(): st.markdown(f'<div class="panel" style="padding:12px;margin-bottom:6px"><b>{html.escape(b.guest)}</b> · {html.escape(b.maison)} · {b.nights} nuits <span class="pill">{html.escape(b.status)}</span><b style="float:right">{b.total} DH</b></div>',unsafe_allow_html=True)
    st.markdown('<div class="section"><h2>Capacité des villes hôtes</h2><p class="muted">hôtels + réseau Dar Diyafa · simulation</p></div>',unsafe_allow_html=True)
    for col,(town,pct,color) in zip(st.columns(4),[("Casablanca","95 %","#dd3153"),("Rabat","72 %","#f0ad1e"),("Marrakech","66 %","#f0ad1e"),("Fès","51 %","#3ec88a")]): col.markdown(f'<div class="panel" style="padding:12px"><b>{town}</b><b style="float:right;color:{color}">{pct}</b><div style="height:9px;background:#4b433d;border-radius:10px;margin:12px 0"><div style="width:{pct};height:100%;background:{color};border-radius:10px"></div></div><span class="muted">Hôtels occupés · chambres Dar Diyafa libres</span></div>',unsafe_allow_html=True)

def why():
    st.markdown('<div class="section"><h2>Pourquoi DAR DIYAFA ?</h2><p class="muted">L’histoire, les problèmes, notre réponse et son impact</p></div>',unsafe_allow_html=True)
    stories=[("1 · La veille du match","Lucía, 23 ans, Madrid","Elle a son billet pour Maroc–Espagne à Casablanca. Hôtels complets. Sur les plateformes, les prix explosent."),("2 · Pendant ce temps, à Maârif","Khadija, 54 ans","Une chambre vide depuis le mariage de sa fille. Elle aimerait accueillir, mais elle ne parle que Darija."),("3 · Avec DAR DIYAFA","Rafiq les réunit","Lucía parle à Rafiq en espagnol ; il connaît ses goûts, lui propose Dar Lalla Khadija, et verrouille sa chambre.")]
    for col,(top_,title,body) in zip(st.columns(3),stories): col.markdown(f'<div class="panel" style="padding:14px;min-height:180px"><small class="muted">{top_}</small><h2>{title}</h2><p>{body}</p></div>',unsafe_allow_html=True)
    st.markdown('<div class="section"><h2>Comparaison point par point</h2></div><div class="panel" style="padding:0;overflow:auto"><table class="table"><tr><th>Critère</th><th>Airbnb</th><th>Couchsurfing</th><th>DAR DIYAFA</th></tr><tr><td>Une chambre = une seule réservation</td><td>⚠ risque si multi-sites</td><td>⚠ informel</td><td>✓ inventaire unique + verrou</td></tr><tr><td>Prix juste les soirs de match</td><td>✕ libre</td><td>✓ gratuit</td><td>✓ plafond 600 DH (garde-fou IA)</td></tr><tr><td>Vivre chez une vraie famille</td><td>⚠ rarement</td><td>✓</td><td>✓ + packs culture</td></tr><tr><td>Catégories vérifiées</td><td>✕</td><td>✕</td><td>✓ Femmes / Hommes / Famille</td></tr><tr><td>Darija et traduction</td><td>✕</td><td>✕</td><td>✓ traduction + vocal</td></tr></table></div>',unsafe_allow_html=True)
    benefits=[("🛏️","Je ne dors pas dehors","Ma chambre est verrouillée pour moi seul·e."),("⚖️","Je paie le prix juste","Plafond des soirs de match, paiement protégé."),("🫖","Je vis le vrai Maroc","Thé d’accueil, tajine, hammam, souk."),("🛡️","Je suis en sécurité","Identités vérifiées, SOS 24h/24.")]
    st.markdown('<div class="section"><h2>Pourquoi un touriste choisit DAR DIYAFA</h2></div>',unsafe_allow_html=True)
    for col,(ico,t,b) in zip(st.columns(4),benefits): col.markdown(f'<div class="panel" style="padding:13px"><h2>{ico}</h2><h3>{t}</h3><p>{b}</p></div>',unsafe_allow_html=True)
    agents=[("🎙 Voix → texte","Le voyageur ou l’hôte parle Darija, FR, ES ou EN."),("🧭 Orchestrateur","Comprend la demande et confie au bon agent."),("🤝 Agents spécialisés","Match, réservation, hôte Darija et traduction."),("⛔ Garde-fous","Prix, profil ou chambre déjà verrouillée."),("🔊 Texte → voix","Rafiq répond dans la langue de la personne.")]
    st.markdown('<div class="section"><h2>Où est l’IA ? <span class="muted">5 agents OpenAI + la voix</span></h2></div>',unsafe_allow_html=True)
    for col,(t,b) in zip(st.columns(5),agents): col.markdown(f'<div class="panel" style="padding:12px"><b>{t}</b><p>{b}</p></div>',unsafe_allow_html=True)

def request(d,actions=True):
    decision=st.session_state.decisions.get(d["id"])
    status=f'<span class="pill">{"Acceptée" if decision=="yes" else "Refusée poliment"}</span>' if decision else ""
    st.markdown(f'<div class="request"><div class="request-head"><div class="av" style="background:{d["c"]}">{d["i"]}</div><div><h3>{d["name"]} <small style="color:#49d99a">✓ identité vérifiée</small></h3><p>{d["meta"]}</p><p><span class="tag">{d["packs"]}</span> <b>{d["total"]}</b> {status}</p>'+("" if decision else f'<p class="quote">« {d["msg"]} »<br>{d["ar"]}</p>')+'</div></div></div>',unsafe_allow_html=True)
    if actions and not decision:
        x,y,_=st.columns([1,1.3,4])
        if x.button("Accepter",key="yes"+d["id"]): st.session_state.decisions[d["id"]]="yes";st.rerun()
        if y.button("Refuser poliment",key="no"+d["id"]): st.session_state.decisions[d["id"]]="no";st.rerun()

def host_dashboard(dars,bks):
    vals=[("2","demandes en attente"),("2","voyageurs confirmés ce mois"),("2 340 DH","revenus du mois"),("62 %","chambres occupées"),("4,9 ★","note des voyageurs")]
    for c,(v,l) in zip(st.columns(5),vals):c.markdown(f'<div class="stat"><b>{v}</b><span>{l}</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="panel todo"><div class="section"><h2>🌞 À faire aujourd’hui</h2><p class="muted">préparé par Rafiq</p></div><ul><li><b>2 demande(s)</b> à accepter ou refuser</li><li>📨 Votre réponse maison demain pour Amira</li><li>⚖️ Votre prix (420 DH) est juste pour Maârif : 430 à 480 DH conseillés</li></ul></div>',unsafe_allow_html=True)
    a,b=st.columns([1.35,1])
    with a:
        st.markdown('<div class="section"><h2>Qui veut venir chez vous</h2><p class="muted">2 en attente</p></div>',unsafe_allow_html=True)
        for d in DEMANDS: request(d)
        st.markdown('<div class="request blocked"><div class="request-head"><div class="av" style="background:#8892a8">M</div><div><h3>Marco B. <small style="color:#fa536c">bloqué automatiquement</small></h3><p>Voyageur (homme) · votre maison est 100 % Femmes</p><p class="quote">Le garde-fou a refusé cette demande et proposé une Dar 100 % Hommes à proximité. Vous n’avez rien à faire.</p></div></div></div>',unsafe_allow_html=True)
    with b:
        st.markdown('<div class="panel" style="padding:14px"><div class="section"><h2>Calendrier des chambres</h2><p class="muted">7 prochains jours</p></div><p class="muted">Ven　Sam　Dim　Lun　Mar　Mer　Jeu</p><p>Chambre 1　 •　 •　 •　 •　 •　 •　 •</p><p>Chambre 2　 •　 •　 •　 •　 •　 •　 •</p></div><div class="panel" style="padding:14px;margin-top:12px"><h2>Mes revenus</h2><p><b>Emma (Pays-Bas)</b><span style="float:right">960 DH</span><br><small class="muted">2 nuits + repas</small></p><p><b>Nour (Égypte)</b><span style="float:right">1 380 DH</span><br><small class="muted">3 nuits + hammam</small></p></div><div class="panel" style="padding:14px;margin-top:12px"><p class="muted">Ma maison · publiée</p><h3>Dar Lalla Khadija · Maârif</h3><span class="pill">100 % Femmes</span> <span class="pill">✓ Hôte vérifiée</span> <span class="pill">420 DH / nuit</span></div>',unsafe_allow_html=True)

def host_house(dars):
    d=dars[dars.name==MY_DAR].iloc[0]
    st.markdown('<div class="section"><h2>Ma maison · Dar Lalla Khadija</h2><p class="muted">visible par les voyageuses</p></div>',unsafe_allow_html=True)
    with st.form("house"):
        st.text_input("Catégorie",value=d.category,disabled=True)
        price=st.number_input("Prix par nuit (DH)",value=int(d.price),min_value=100,max_value=2000,step=10)
        st.multiselect("Packs culturels proposés",["Repas maison","Visite souk","Hammam","Atelier cuisine"],default=[x for x in json.loads(d.packs) if x in ["Repas maison","Visite souk","Hammam","Atelier cuisine"]])
        st.text_area("Règles de la maison",value=d.rules)
        save=st.form_submit_button("Enregistrer")
    if save:
        if price>600: st.error("Prix supérieur au plafond des soirs de match (600 DH) : refusé par le garde-fou.")
        else: db.update_price(int(d.id),int(price));st.success("Maison enregistrée et republiée en FR, EN et ES.")

def host_messages():
    st.markdown('<div class="section"><h2>Messages avec Lucía <small class="muted">ES</small></h2><p class="muted">Vous écrivez en Darija, elle lit en espagnol</p></div><div class="panel" style="padding:17px"><div style="border:1px solid #443931;background:#171411;border-radius:13px;padding:13px;max-width:82%"><b>Hola Khadija, llego a medianoche después del partido. ¡Gracias!</b><p style="text-align:right;color:#d6c2a7">سلام خديجة، غادي نوصل مع الطناش من بعد الماتش. شكراً</p></div></div>',unsafe_allow_html=True)
    with st.form("message",clear_on_submit=True):
        text=st.text_input("Message à Lucía",placeholder="Écrivez en Darija… ex : merhba bik, ghadi nkhelli lik atay",label_visibility="collapsed");sent=st.form_submit_button("↑ Envoyer",use_container_width=True)
    if sent and text: handle_message("Traduis en espagnol ce message : "+text,"hote",False,"host");st.success("Message envoyé et traduit pour Lucía.")

def app(space):
    top(space);dars,bks=db.list_dars(),db.list_bookings();main,side=st.columns([3.1,1],gap="medium")
    with main:
        p=st.session_state.trav_page if space=="traveler" else st.session_state.host_page
        if space=="traveler":
            if p in ["Parcours voyageur","Maisons"]: houses(dars,bks)
            elif p=="Mes réservations":
                st.markdown('<div class="section"><h2>Mes réservations</h2><p class="muted">Vos séjours et expériences culturelles</p></div>',unsafe_allow_html=True)
                if bks.empty: st.info("Aucune réservation pour le moment. Découvrez les maisons pour commencer.")
                else:
                    for _,b in bks.iterrows(): st.markdown(f'<div class="panel" style="padding:14px;margin-bottom:8px"><h2>{html.escape(b.maison)}</h2><p>{html.escape(b.ville)} · arrivée {b.checkin} · {b.nights} nuits <b style="float:right">{b.total} DH</b></p><span class="pill">{html.escape(b.status)}</span></div>',unsafe_allow_html=True)
            else: why()
        else:
            if p=="Tableau de bord": host_dashboard(dars,bks)
            elif p=="Demandes":
                st.markdown('<div class="section"><h2>Demandes de réservation</h2><p class="muted">traduites automatiquement en Darija</p></div>',unsafe_allow_html=True)
                for d in DEMANDS: request(d)
            elif p=="Ma maison": host_house(dars)
            elif p=="Messages": host_messages()
            else: why()
        st.markdown('<p class="muted" style="margin-top:22px">Prototype DAR DIYAFA — Codex AI Hackathon · données fictives · agents OpenAI (Agents SDK : orchestrateur, handoffs, outils, garde-fous).</p>',unsafe_allow_html=True)
    with side: agent(space)

if st.session_state.space is None: welcome()
else: app(st.session_state.space)
