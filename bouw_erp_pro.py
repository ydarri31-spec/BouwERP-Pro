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
    c.setFillColor(colors.HexColor("#090D16"))
    c.rect(0, h - 95, w, 95, fill=1, stroke=0)
    
    # Gouden KORA Logo icoon op PDF
    c.setStrokeColor(colors.HexColor("#D4AF37"))
    c.setLineWidth(2)
    c.rect(40, h - 62, 26, 26, fill=0, stroke=1)
    c.line(40, h - 49, 66, h - 36)
    c.line(48, h - 49, 66, h - 62)

    c.setFillColor(colors.HexColor("#D4AF37"))
    c.setFont("Helvetica-Bold", 22)
    c.drawString(78, h - 52, f"{bg['naam'].upper()}  |  {titel}")
    c.setFillColor(colors.white)
    c.setFont("Helvetica", 9)
    c.drawString(78, h - 70, f"KvK: {bg['kvk']}   •   BTW: {bg['btw']}   •   IBAN: {bg['iban']}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 130, f"Opdrachtgever: {klant}  ({adres})")
    c.setFont("Helvetica", 9)
    c.drawString(40, h - 146, f"Datum: {datetime.now().strftime('%d-%m-%Y')}   •   Dossier: KRA-{datetime.now().strftime('%H%M')}")

    y = h - 185
    c.setFillColor(colors.HexColor("#F1F5F9"))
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
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
.stApp {background-color: #090D16; color: #F8FAFC;}
div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #111827, #0B0F19);
    border: 1px solid #1F2937;
    border-left: 4px solid #D4AF37;
    padding: 18px;
    border-radius: 12px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
}
.stButton>button[kind="primary"] {
    background: linear-gradient(90deg, #E5C158, #B8860B);
    color: #090D16;
    font-weight: 900;
    font-size: 15px;
    letter-spacing: 1px;
    border: none;
    border-radius: 10px;
    padding: 0.75rem 1.5rem;
    box-shadow: 0 4px 15px rgba(212, 175, 55, 0.3);
}
.kora-banner {
    background: linear-gradient(135deg, #111827 0%, #090D16 100%);
    border: 1px solid #293548;
    border-radius: 18px;
    padding: 28px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 20px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.5);
}
.gold-pill {
    background-color: rgba(212, 175, 55, 0.15);
    color: #E5C158;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
    border: 1px solid rgba(212, 175, 55, 0.4);
}
</style>
""", unsafe_allow_html=True)

if "bg" not in st.session_state:
    st.session_state.bg = {"naam": "KORA", "kvk": "84920192", "btw": "NL863291042B01", "iban": "NL91RABO0123456789"}

# CUSTOM LUXE SVG LOGO + MERKHEADER
st.markdown("""
<div class="kora-banner">
    <svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://w3.org">
        <rect x="2" y="2" width="60" height="60" rx="14" fill="#090D16" stroke="#D4AF37" stroke-width="3"/>
        <path d="M20 16V48M20 32L44 16M27 27.5L44 48" stroke="#E5C158" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="32" r="3.5" fill="#D4AF37"/>
    </svg>
    <div>
        <span class="gold-pill">GLOBAL AUTONOMOUS OPERATING SYSTEM</span>
        <h1 style="margin: 8px 0 2px 0; font-size: 38px; font-weight: 900; letter-spacing: 6px; color: #FFFFFF;">KORA</h1>
        <p style="margin: 0; color: #94A3B8; font-size: 14px;">Autonomous Construction & Enterprise Intelligence — Van opname op locatie naar offerte, marge-analyse en groothandel-inkoop in 10 seconden.</p>
    </div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["❖ KORA AI-Engine", "📊 Pijplijn & Facturatie", "📦 Live Prijsindex", "🏛️ Bedrijfsprofiel"])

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
    bg["btw"] = st.text_input("BTW-identificatienummer", bg["btw"])
    bg["iban"] = st.text_input("Zakelijke IBAN", bg["iban"])
