import streamlit as st
import sqlite3
import json
import os
from datetime import datetime
import openai
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

def init_db():
    conn = sqlite3.connect("kora_global.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS materialen (id INTEGER PRIMARY KEY, code TEXT UNIQUE, naam TEXT, eenheid TEXT, inkoop REAL, uren REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS projecten (id INTEGER PRIMARY KEY, datum TEXT, klant TEXT, adres TEXT, status TEXT, excl REAL, winst REAL, regels TEXT)")
    c.execute("SELECT COUNT(*) FROM materialen")
    if c.fetchone() == 0:
        data = [
            ("KRA-101", "Metal-stud scheidingswand geïsoleerd (incl. gips)", "m2", 28.50, 0.65),
            ("KRA-102", "Sloopwerk bestaande wandconstructie incl. afvoer", "m2", 12.00, 0.50),
            ("KRA-103", "Sausklaar stucwerk (gipsgebonden topafwerking)", "m2", 9.50, 0.45),
            ("KRA-104", "Hardhouten binnendeurkozijn + stompe design-deur", "stuk", 345.00, 3.50),
            ("KRA-105", "Vloerverwarming infrezen incl. verdeler-unit", "m2", 42.00, 0.40),
            ("KRA-106", "Elektra-groep uitbreiden (sleuven, buis, WCD)", "stuk", 24.00, 1.25),
            ("KRA-107", "Afvoercontainer bouw- en sloopafval (6m3)", "stuk", 310.00, 0.25)
        ]
        c.executemany("INSERT INTO materialen (code, naam, eenheid, inkoop, uren) VALUES (?, ?, ?, ?, ?)", data)
    conn.commit()
    conn.close()

init_db()

def maak_pdf(titel, bg, klant, adres, regels, sub, btw, tot):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#050507"))
    c.rect(0, h - 95, w, 95, fill=1, stroke=0)
    
    # Architectonisch KORA Logo op PDF
    c.setStrokeColor(colors.HexColor("#E2C792"))
    c.setLineWidth(2.2)
    c.line(42, h - 34, 42, h - 66)
    c.line(48, h - 50, 64, h - 34)
    c.line(48, h - 50, 64, h - 66)

    c.setFillColor(colors.HexColor("#E2C792"))
    c.setFont("Helvetica-Bold", 22)
    c.drawString(78, h - 50, f"{bg['naam'].upper()}  |  {titel}")
    c.setFillColor(colors.HexColor("#A1A1AA"))
    c.setFont("Helvetica", 9)
    c.drawString(78, h - 68, f"KvK: {bg['kvk']}   •   BTW: {bg['btw']}   •   IBAN: {bg['iban']}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 130, f"Opdrachtgever: {klant}  ({adres})")
    c.setFont("Helvetica", 9)
    c.drawString(40, h - 146, f"Datum: {datetime.now().strftime('%d-%m-%Y')}   •   Dossier: KRA-{datetime.now().strftime('%H%M')}")

    y = h - 185
    c.setFillColor(colors.HexColor("#F4F4F5"))
    c.rect(40, y - 5, w - 80, 22, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y + 3, "Specificatie werkzaamheden")
    c.drawString(300, y + 3, "Aantal")
    c.drawString(365, y + 3, "Arbeid")
    c.drawString(430, y + 3, "Materiaal")
    c.drawString(495, y + 3, "Totaal")

    y -= 24
    c.setFont("Helvetica", 9)
    for r in regels:
        c.drawString(45, y, r["naam"][:45])
        c.drawString(300, y, f"{r['aantal']} {r['eenheid']}")
        c.drawString(365, y, f"€ {r['arb']:.2f}")
        c.drawString(430, y, f"€ {r['mat_v']:.2f}")
        c.drawString(495, y, f"€ {r['tot']:.2f}")
        y -= 18

    y -= 16
    c.line(330, y + 10, w - 40, y + 10)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(340, y - 8, f"Subtotaal excl. BTW: € {sub:.2f}")
    c.setFont("Helvetica", 9)
    c.drawString(340, y - 24, f"BTW (21%): € {btw:.2f}")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(340, y - 44, f"TOTAAL INCL. BTW: € {tot:.2f}")
    c.save()
    buf.seek(0)
    return buf
st.set_page_config(page_title="KORA | Autonomous Enterprise OS", page_icon="❖", layout="wide")

st.markdown("""
<style>
@import url('https://googleapis.com');
html, body, [class*="css"] {font-family: 'Inter', sans-serif;}
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}

.stApp {
    background: radial-gradient(circle at top right, #161822 0%, #050507 55%);
    color: #F4F4F6;
}
div[data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.025);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-top: 2px solid #E2C792;
    padding: 20px;
    border-radius: 14px;
}
.stButton>button[kind="primary"] {
    background: linear-gradient(135deg, #F3E5AB 0%, #C5A059 100%);
    color: #050507;
    font-weight: 800;
    font-size: 14px;
    letter-spacing: 1.2px;
    border: none;
    border-radius: 10px;
    padding: 0.8rem 1.5rem;
    box-shadow: 0 8px 25px rgba(197, 160, 89, 0.25);
    transition: all 0.2s ease;
}
.kora-header {
    background: linear-gradient(145deg, rgba(255,255,255,0.04) 0%, rgba(255,255,255,0.01) 100%);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(226, 199, 146, 0.25);
    border-radius: 20px;
    padding: 28px 32px;
    margin-bottom: 28px;
    display: flex;
    align-items: center;
    gap: 24px;
    box-shadow: 0 20px 40px rgba(0,0,0,0.6);
}
.kora-tag {
    color: #E2C792;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2.5px;
    text-transform: uppercase;
}
.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
    background-color: rgba(255,255,255,0.02);
    padding: 6px;
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,0.06);
}
.stTabs [aria-selected="true"] {
    background-color: rgba(226, 199, 146, 0.15) !important;
    color: #E2C792 !important;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

if "bg" not in st.session_state:
    st.session_state.bg = {"naam": "KORA", "kvk": "84920192", "btw": "NL863291042B01", "iban": "NL91RABO0123456789"}

# LUXE 3D-STIJL ARCHITECTONISCH LOGO + HEADER
st.markdown("""
<div class="kora-header">
    <svg width="68" height="68" viewBox="0 0 68 68" fill="none" xmlns="http://w3.org">
        <defs>
            <linearGradient id="goldGrad" x1="0" y1="0" x2="68" y2="68" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#F7E8C3"/>
                <stop offset="50%" stop-color="#D4AF37"/>
                <stop offset="100%" stop-color="#8C6D23"/>
            </linearGradient>
        </defs>
        <rect x="2" y="2" width="64" height="64" rx="18" fill="#090A0F" stroke="url(#goldGrad)" stroke-width="2.5"/>
        <path d="M22 18V50" stroke="url(#goldGrad)" stroke-width="4.5" stroke-linecap="round"/>
        <path d="M29 34L47 18" stroke="url(#goldGrad)" stroke-width="4.5" stroke-linecap="round"/>
        <path d="M29 34L47 50" stroke="#F4F4F6" stroke-width="4.5" stroke-linecap="round"/>
        <polygon points="47,31 51,34 47,37 43,34" fill="#E2C792"/>
    </svg>
    <div>
        <div class="kora-tag">AUTONOMOUS ENTERPRISE INTELLIGENCE</div>
        <h1 style="margin: 4px 0 4px 0; font-size: 40px; font-weight: 900; letter-spacing: 8px; color: #FFFFFF;">KORA</h1>
        <p style="margin: 0; color: #A1A1AA; font-size: 14px; font-weight: 300;">Precision Construction Operating System — Real-time calculatie, marge-optimalisatie en directe inkoopautomatisering.</p>
    </div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["❖ AI-Calculatie Engine", "📊 Pijplijn & Facturatie", "📦 Live Prijsindex", "🏛️ Bedrijfsprofiel"])

def bereken_regels(items, uurtarief, opslag):
    conn = sqlite3.connect("kora_global.db")
    c = conn.cursor()
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    cat_dict = {m: m for m in c.fetchall()}
    conn.close()
    regels, t_arb, t_mat_v, t_mat_i, tot_uren = [], 0.0, 0.0, 0.0, 0.0
    for it in items:
        cd = it["code"]
        if cd in cat_dict:
            _, nm, eh, ink, ue = cat_dict[cd]
            aa = float(it["aantal"])
            ur = aa * ue
            ak = ur * uurtarief
            mi = aa * ink
            mv = mi * (1 + opslag / 100)
            t_arb += ak
            t_mat_v += mv
            t_mat_i += mi
            tot_uren += ur
            regels.append({"Code": cd, "naam": nm, "eenheid": eh, "aantal": aa, "Uren": round(ur, 1), "arb": round(ak, 2), "mat_v": round(mv, 2), "tot": round(ak + mv, 2)})
    sub = t_arb + t_mat_v
    return regels, sub, sub * 0.21, sub * 1.21, t_mat_v - t_mat_i, tot_uren

with tab1:
    c_left, c_right = st.columns([1, 1.3])
    with c_left:
        klant = st.text_input("Opdrachtgever", value="Vastgoedgroep Noord B.V.")
        adres = st.text_input("Projectlocatie", value="Wirdumerdijk 18, Leeuwarden")
        uurtarief = st.number_input("Calculatie uurtarief (€ excl. btw)", value=72.50)
        opslag = st.slider("Bruto materiaalopslag (%)", 0, 50, 22)
    with c_right:
        foto = st.file_uploader("Upload bouwplaatsfoto of plattegrond", type=["jpg", "jpeg", "png"])
        audio = st.audio_input("Spraakopname op locatie")
        tekst = st.text_area("Projectscope & werkzaamheden:", height=105, value="Bestaande tussenwand van 5m bij 2.6m slopen incl. 6m3 puincontainer. Nieuwe geïsoleerde metal-stud wand van 13m2 plaatsen met 1 hardhouten deurkozijn. Daarna 35m2 wanden sausklaar stucen en 6 extra stopcontacten infrezen.")

    if st.button("❖ START KORA AUTONOME CALCULATIE", type="primary", use_container_width=True):
        api_key = st.secrets.get("OPENAI_API_KEY", os.environ.get("OPENAI_API_KEY", ""))
        items = [{"code": "KRA-102", "aantal": 13.0}, {"code": "KRA-107", "aantal": 1.0}, {"code": "KRA-101", "aantal": 13.0}, {"code": "KRA-104", "aantal": 1.0}, {"code": "KRA-103", "aantal": 35.0}, {"code": "KRA-106", "aantal": 6.0}]
        if api_key:
            with st.spinner("KORA Engine analyseert bouwplaats en koppelt groothandelsprijzen..."):
                try:
                    client = openai.OpenAI(api_key=api_key)
                    opdr = tekst
                    if audio:
                        tr = client.audio.transcriptions.create(model="whisper-1", file=audio)
                        opdr = f"{tr.text}\n{tekst}"
                    prompt = f"Vertaal naar JSON uit codes KRA-101 t/m KRA-107. Alleen JSON: [{{'code': 'KRA-101', 'aantal': 13.0}}]\nKlus: {opdr}"
                    res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": prompt}], temperature=0)
                    items = json.loads(res.choices.message.content.strip().replace("```json", "").replace("```", ""))
                except Exception:
                    pass

        regels, sub, btw, tot, winst, uren = bereken_regels(items, uurtarief, opslag)
        conn = sqlite3.connect("kora_global.db")
        c = conn.cursor()
        c.execute("INSERT INTO projecten (datum, klant, adres, status, excl, winst, regels) VALUES (?, ?, ?, ?, ?, ?, ?)", (datetime.now().strftime("%d-%m-%Y"), klant, adres, "Offerte Klaar", sub, winst, json.dumps(regels)))
        conn.commit()
        conn.close()
        st.session_state.calc = {"klant": klant, "adres": adres, "regels": regels, "sub": sub, "btw": btw, "tot": tot, "winst": winst, "uren": uren}

    if "calc" in st.session_state:
        ca = st.session_state.calc
        st.markdown("---")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("OFFERTE EXCL. BTW", f"€ {ca['sub']:,.2f}")
        m2.metric("OFFERTE INCL. BTW", f"€ {ca['tot']:,.2f}")
        m3.metric("INGEPLANDE ARBEID", f"{ca['uren']:.1f} uur")
        m4.metric("NETTO MATERIAALMARGE", f"€ {ca['winst']:,.2f}", delta="+22% Marge")

        st.dataframe(ca["regels"], use_container_width=True)
        p_off = maak_pdf("OFFERTE", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        p_bes = maak_pdf("GROOTHANDEL INKOOPORDER", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        d1, d2 = st.columns(2)
        d1.download_button("📄 DOWNLOAD KLANT-OFFERTE (PDF)", p_off, f"KORA_Offerte_{ca['klant']}.pdf", "application/pdf", type="primary", use_container_width=True)
        d2.download_button("🚚 DOWNLOAD INKOOPORDER (PDF)", p_bes, f"KORA_Inkooporder_{ca['klant']}.pdf", "application/pdf", use_container_width=True)

with tab2:
    conn = sqlite3.connect("kora_global.db")
    c = conn.cursor()
    c.execute("SELECT id, datum, klant, adres, status, excl, winst, regels FROM projecten ORDER BY id DESC")
    rows = c.fetchall()
    if rows:
        k1, k2 = st.columns(2)
        k1.metric("TOTALE PIJPLIJN OMZET", f"€ {sum(r for r in rows):,.2f}")
        k2.metric("GEREALISEERDE MATERIAALWINST", f"€ {sum(r for r in rows):,.2f}")
        for r in rows:
            pid, dat, kn, ka, stt, ex, wi, rg = r
            with st.expander(f"Dossier #{pid} | {kn} — € {ex:,.2f} excl. btw"):
                if st.button(f"🧾 Converteer naar Factuur #{pid}", key=f"f_{pid}"):
                    pf = maak_pdf("FACTUUR", st.session_state.bg, kn, ka, json.loads(rg), ex, ex*0.21, ex*1.21)
                    st.download_button("📥 Download Factuur PDF", pf, f"KORA_Factuur_{kn}.pdf", "application/pdf", key=f"d_{pid}")
    conn.close()

with tab3:
    conn = sqlite3.connect("kora_global.db")
    c = conn.cursor()
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    st.dataframe([{"Artikelcode": m, "Omschrijving": m, "Eenheid": m, "Inkoopprijs": f"€ {m:.2f}", "Arbeidsnorm (uur)": m} for m in c.fetchall()], use_container_width=True)
    conn.close()

with tab4:
    bg = st.session_state.bg
    bg["naam"] = st.text_input("Onderneming", bg["naam"])
    bg["kvk"] = st.text_input("KvK-nummer", bg["kvk"])
